import os
import re
import time
import traceback

from couchpotato import get_db
from couchpotato.api import addApiView
from couchpotato.core.event import addEvent, fireEvent
from couchpotato.core.helpers.encoding import toUnicode, sp
from couchpotato.core.helpers.variable import splitString, getIdentifier, getTitle
from couchpotato.core.logger import CPLog
from couchpotato.core.plugins.base import Plugin
from couchpotato.core.plugins import subtitle_providers as providers
from couchpotato.core.plugins.subtitle_providers import extractSrt, splitSlug
from subliminal.language import Language, LANGUAGES
from subliminal.videos import Video


log = CPLog(__name__)

autoload = 'Subtitle'


class Subtitle(Plugin):
    """
    Subtitles, searched by IMDb id. yts-subs.com (no account, timed for the YIFY/YTS releases this app mostly
    downloads) is the default; the other sources are opt-in switches in Settings -> Subtitles
    (subtitle_providers.py). Each subtitle is saved as "<movie file>.<lang>.srt", the name Plex and Kodi pick up
    next to the video.
    """

    search_url = providers.YtsSubs.search_url
    download_url = providers.YtsSubs.download_url

    def __init__(self):
        addEvent('renamer.before', self.searchSingle)

        addApiView('subtitle.library', self.libraryView, docs = {
            'desc': 'Download missing subtitles for every movie already in the library',
            'return': {'type': 'object', 'example': """{'success': True, 'added': 3, 'checked': 20}"""}
        })
        addApiView('subtitle.search', self.searchView, docs = {
            'desc': 'The subtitles yts-subs.com has for a movie in one language (Movie details -> Subtitles)',
            'params': {
                'id': {'desc': 'Media id'},
                'language': {'desc': '2 letter code; default = the first language in Settings'},
            },
            'return': {'type': 'object', 'example': """{'success': True, 'language': 'en', 'subtitles': [{'slug': ..., 'matches': True}], 'chosen': None, 'in_library': True}"""}
        })
        addApiView('subtitle.choose', self.chooseView, docs = {
            'desc': 'Use this subtitle for the movie. In the library: written next to the file now (the old one kept as .srt.bak). '
                    'Still downloading: remembered and written when the movie reaches the library.',
            'params': {
                'id': {'desc': 'Media id'},
                'language': {'desc': '2 letter code'},
                'slug': {'desc': 'Subtitle id from subtitle.search'},
            },
            'return': {'type': 'object', 'example': """{'success': True, 'saved': True, 'filename': 'Movie (2023).en.srt'}"""}
        })

    def searchSingle(self, group):
        """ Called by the renamer before it moves a download; subtitles added here are renamed with the movie """
        if self.isDisabled(): return

        try:
            movie_files = group['files']['movie']
            identifier = group.get('identifier') or getIdentifier(group.get('media') or {})
            if len(movie_files) != 1 or not identifier:
                return False  # multi-part releases have no single file to name the subtitle after

            movie_file = sp(toUnicode(movie_files[0]))
            have = set(sum(list(group['subtitle_language'].values()), []))
            release_name = '%s %s' % (group.get('dirname') or '', os.path.basename(movie_file))

            for lang in self.getLanguages():
                if lang in have and not self.conf('force'):
                    continue

                chosen = (group.get('media') or {}).get('subtitle_choice', {}).get(lang)
                path = self.download(identifier, lang, movie_file, release_name, slug = chosen, media = group.get('media'))
                if path:
                    group['files']['subtitle'].append(path)
                    group['before_rename'].append(path)
                    group['subtitle_language'][path] = [lang]
                language = languageName(lang) or lang
                fireEvent('history.add', 'subtitle' if path else 'subfail', media = group.get('media'),
                          detail = ('%s from %s' % (language, self.last_source)) if path else
                          'No %s subtitle on %s yet' % (language, self.sourceNames(lang)))

            return True
        except:
            log.error('Failed searching for subtitle: %s', traceback.format_exc())

        return False

    def libraryView(self, **kwargs):
        if self.isDisabled():
            return {'success': False, 'error': 'Subtitles are disabled'}

        checked = added = 0
        for media in fireEvent('media.with_status', 'done', types = 'movie', single = True) or []:
            identifier = getIdentifier(media)
            for release in fireEvent('release.for_media', media['_id'], single = True) or []:
                movie_files = (release.get('files') or {}).get('movie') or []
                if release.get('status') != 'done' or len(movie_files) != 1 or not os.path.isfile(movie_files[0]):
                    continue

                checked += 1
                movie_file = sp(movie_files[0])
                have = self.existingLanguages(movie_file)
                chosen = media.get('subtitle_choice') or {}
                for lang in self.getLanguages():
                    if lang not in have and self.download(identifier, lang, movie_file, os.path.basename(movie_file), slug = chosen.get(lang), media = media):
                        added += 1

        log.info('Library subtitles: %s added, %s movies checked', (added, checked))
        return {'success': True, 'added': added, 'checked': checked}

    def existingLanguages(self, movie_file):
        """ Languages of the subtitles already next to, or embedded in, a movie file """
        try:
            # An embedded image track (PGS/VobSub) still gets an .srt: Plex would have to burn it in
            return set(s.language.alpha2 for s in Video.from_path(movie_file).scan()
                       if s.language and getattr(s, 'is_text', True))
        except:
            log.debug('Failed scanning %s for subtitles: %s', (movie_file, traceback.format_exc()))
            return set()

    last_source = providers.YtsSubs.label

    def enabledProviders(self, lang = None):
        """ The switched-on providers that can search movies (in this language), yts-subs first """
        found = []
        for p in providers.PROVIDERS:
            on = self.conf(p.key)
            if p.default if on is None else on in (True, 1, '1', 'True', 'true'):
                if p.movies and (lang is None or p.handles(lang)):
                    found.append(p)
        return found

    def sourceNames(self, lang):
        return ', '.join(p.label for p in self.enabledProviders(lang)) or 'any subtitle source'

    def movieInfo(self, identifier, media = None):
        info = (media or {}).get('info') or {}
        return {'imdb': identifier, 'title': getTitle(media) if media else None, 'year': info.get('year')}

    def download(self, identifier, lang, movie_file, release_name, slug = None, replace = False, media = None):
        """ Save a subtitle as "<movie file>.<lang>.srt"; returns its path or None.

        :param slug: this exact subtitle (chosen on Movie details; "<provider>:<id>", bare = yts-subs),
                     else the best match for the release from the first switched-on source that has one
        :param replace: write over an existing subtitle, keeping it as "<name>.srt.bak"
        """
        target = '%s.%s.srt' % (os.path.splitext(movie_file)[0], lang)
        if os.path.isfile(target) and not replace:
            return target

        if slug:
            provider, row_id = splitSlug(slug)
            picks = [(provider, row_id, slug)] if provider else []
        else:
            picks = []
            for provider in self.enabledProviders(lang):
                rows = providers.safeRows(provider, self, self.movieInfo(identifier, media), lang)
                if rows:
                    best = max(rows, key = lambda c: matchScore(c, release_name))
                    picks.append((provider, splitSlug(best['slug'])[1], best['releases'][0] if best['releases'] else best['slug']))
            if not picks:
                log.info('No %s subtitle for %s on %s', (lang, identifier, self.sourceNames(lang)))
                return None

        for provider, row_id, name in picks:
            try:
                srt = provider.fetch(self, row_id)
            except:
                log.info('Failed downloading subtitle %s from %s: %s', (row_id, provider.label, traceback.format_exc()))
                continue
            if not srt:
                log.info('No .srt inside subtitle %s from %s', (row_id, provider.label))
                continue

            if os.path.isfile(target):
                os.replace(target, target + '.bak')
            with open(target, 'wb') as f:
                f.write(srt)

            self.last_source = provider.label
            log.info('Found subtitle (%s) for %s from %s: %s', (lang, os.path.basename(movie_file), provider.label, name))
            return target

        return None

    def candidates(self, identifier, lang):
        """ The yts-subs rows for a movie in one language; None when the page could not be read """
        return providers.BY_KEY['yts_subs'].rows(self, {'imdb': identifier}, lang)

    # ----- Movie details -> Subtitles -----

    def libraryFile(self, media):
        """ (movie file, release name) when the movie is in the library as one file, else (None, release name) """
        release_name = ''
        newest = 0
        for release in fireEvent('release.for_media', media['_id'], single = True) or []:
            status = release.get('status')
            if status not in ('snatched', 'downloaded', 'done', 'seeding'):
                continue
            movie_files = (release.get('files') or {}).get('movie') or []
            if status == 'done' and len(movie_files) == 1 and os.path.isfile(sp(movie_files[0])):
                movie_file = sp(movie_files[0])
                return movie_file, '%s %s' % ((release.get('info') or {}).get('name') or '', os.path.basename(movie_file))
            if (release.get('last_edit') or 0) >= newest:
                newest = release.get('last_edit') or 0
                release_name = (release.get('info') or {}).get('name') or ''
        return None, release_name

    def searchView(self, id = None, language = None, **kwargs):
        try:
            media = get_db().get('id', id)
        except:
            return {'success': False, 'error': 'Movie not found'}

        identifier = getIdentifier(media)
        lang = languageCode(language) if language else (self.getLanguages() or ['en'])[0]
        settings_langs = [l for l in self.getLanguages() if languageName(l)]
        movie_file, release_name = self.libraryFile(media)

        rows = None
        sources = {}
        if identifier:
            rows = []
            for provider in self.enabledProviders():
                if provider.key == 'yts_subs':
                    # one page holds every language: it also fills the language menu
                    page = provider.page(self, identifier)
                    found = parseSubtitles(pageText(page)) if page is not None else []
                elif provider.handles(lang):
                    found = providers.safeRows(provider, self, self.movieInfo(identifier, media), lang) or []
                else:
                    continue
                for row in found:
                    sources[row['slug']] = provider.label
                rows.extend(found)

        # Languages for the menu: Settings first, then whatever the site has for this movie
        languages = [{'code': l, 'name': languageName(l), 'count': 0} for l in settings_langs]
        by_code = dict((l['code'], l) for l in languages)
        for row in rows or []:
            if not row['code']:
                continue
            if row['code'] not in by_code:
                by_code[row['code']] = {'code': row['code'], 'name': row['language'], 'count': 0}
                languages.append(by_code[row['code']])
            by_code[row['code']]['count'] += 1
        if lang and lang not in by_code and languageName(lang):
            languages.insert(0, {'code': lang, 'name': languageName(lang), 'count': 0})

        mine = [r for r in rows or [] if r['code'] == lang]
        best = max(mine, key = lambda c: matchScore(c, release_name)) if mine and release_name else None
        subtitles = [{
            'slug': r['slug'],
            'name': r['releases'][0] if r['releases'] else r['slug'],
            'releases': r['releases'],
            'uploader': r['uploader'],
            'rating': r['rating'],
            'made_for': madeFor(r['releases']),
            'source': sources.get(r['slug'], providers.YtsSubs.label),
            'matches': bool(best is r and matchBonus(r, release_name) > 0),
        } for r in sorted(mine, key = lambda c: -matchScore(c, release_name))]

        target = '%s.%s.srt' % (os.path.splitext(movie_file)[0], lang) if movie_file else None
        return {
            'success': rows is not None,
            'error': None if rows is not None else 'This movie has no IMDb id',
            'language': lang,
            'language_name': languageName(lang) or lang,
            'languages': languages,
            'subtitles': subtitles,
            'sources': [p.label for p in self.enabledProviders(lang)],
            'chosen': (media.get('subtitle_choice') or {}).get(lang),
            'in_library': bool(movie_file),
            'has_file': bool(target and os.path.isfile(target)),
            'filename': os.path.basename(target) if target else '%s.%s.srt' % (getTitle(media) or 'Movie', lang),
        }

    def chooseView(self, id = None, language = None, slug = None, **kwargs):
        lang = languageCode(language or '')
        if not lang or not slug or not re.match(r'^([a-z0-9_]+:)?[A-Za-z0-9._-]+$', slug) or not splitSlug(slug)[0]:
            return {'success': False, 'error': 'Pick a language and a subtitle'}

        db = get_db()
        try:
            media = db.get('id', id)
        except:
            return {'success': False, 'error': 'Movie not found'}

        movie_file, release_name = self.libraryFile(media)
        path = None
        if movie_file:
            path = self.download(getIdentifier(media), lang, movie_file, release_name, slug = slug, replace = True, media = media)
            if not path:
                return {'success': False, 'error': 'Could not download that subtitle from %s, try another one' % splitSlug(slug)[0].label}

        # Remember it: the renamer uses it when the movie arrives, and the page shows "chosen"
        media = db.get('id', media['_id'])
        choice = media.get('subtitle_choice') or {}
        choice[lang] = slug
        media['subtitle_choice'] = choice
        db.update(media)

        media_id = media['_id'].decode('utf-8') if isinstance(media['_id'], bytes) else media['_id']
        if path:
            fireEvent('history.add', 'subtitle', media = media,
                      detail = '%s chosen on Movie details, from %s' % (languageName(lang) or lang, splitSlug(slug)[0].label))
            fireEvent('notify.frontend', type = 'subtitle.saved', data = {
                'media_id': media_id, 'language': lang, 'slug': slug, 'filename': os.path.basename(path), 'at': int(time.time())
            })

        return {
            'success': True,
            'saved': bool(path),
            'language': lang,
            'slug': slug,
            'filename': os.path.basename(path) if path else None,
        }

    def getLanguages(self):
        return splitString(self.conf('languages'))


def pageText(page):
    """ getCache gives bytes; toUnicode(bytes) is the "b'...'" repr, where every newline is a literal \\n and the
    rating regex never matched (all ratings 0) """
    if isinstance(page, bytes):
        return page.decode('utf-8', 'replace')
    return page or ''


# yts-subs names that are not plain language names
SITE_LANGUAGES = {
    'farsi/persian': 'fa',
    'brazillian portuguese': 'pt',
    'brazilian portuguese': 'pt',
    'chinese bg code': 'zh',
    'big 5 code': 'zh',
}


def languageCode(name):
    """ 'Arabic' / 'ar' / 'Farsi/Persian' / 'Greek' -> 'ar' / 'ar' / 'fa' / 'el'; None when unknown """
    name = (name or '').strip().lower()
    if not name:
        return None
    if name in SITE_LANGUAGES:
        return SITE_LANGUAGES[name]
    if not NAME_CODES:
        for alpha3, _, alpha2, english, _ in LANGUAGES:
            if not alpha2:
                continue
            NAME_CODES.setdefault(alpha2, alpha2)
            NAME_CODES.setdefault(alpha3, alpha2)
            # 'Spanish; Castilian', 'Greek, Modern (1453-)': every part before ; , ( is a name
            for part in re.split(r'[;(]', english):
                part = part.strip().lower()
                if part:
                    NAME_CODES.setdefault(part, alpha2)
                    NAME_CODES.setdefault(part.split(',')[0].strip(), alpha2)
    for part in [name] + re.split(r'[/;,]', name):
        code = NAME_CODES.get(part.strip())
        if code:
            return code
    return None


NAME_CODES = {}


def languageName(code):
    """ 'es' -> 'Spanish' (subliminal says 'Spanish; Castilian') """
    try:
        return re.split(r'[;,(]', Language(code).name)[0].strip()
    except:
        return None


def parseSubtitles(html, language = None):
    """ The subtitle rows of a yts-subs movie page: [{'slug', 'rating', 'releases', 'language', 'code', 'uploader'}].

    :param language: only rows in this language, as a name ('English') or a code ('en')
    """
    want = languageCode(language) if language else None
    found = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        lang = re.search(r'class="sub-lang">([^<]+)<', row)
        slug = re.search(r'href="/subtitles/([^"/]+)"', row)
        if not lang or not slug:
            continue
        name = lang.group(1).strip()
        code = languageCode(name)
        if language and not (want and code == want) and name.lower() != language.lower():
            continue

        rating = re.search(r'class="rating-cell">\s*<span[^>]*>(-?\d+)<', row)
        names = re.search(r'</span>(.*?)</a>', row[slug.start():], re.S)
        uploader = re.search(r'class="uploader-cell">([^<]*)<', row)
        releases = [re.sub(r'\s+', ' ', n).strip() for n in re.split(r'<br\s*/?>', names.group(1) if names else '')]
        found.append({
            'slug': slug.group(1),
            'rating': int(rating.group(1)) if rating else 0,
            'releases': [n for n in releases if n],
            'language': name,
            'code': code,
            'uploader': uploader.group(1).strip() if uploader else '',
        })

    return found


def madeFor(releases):
    """ What a subtitle was timed for, in a word: YIFY, a release group, WEB or BluRay (from the first name it lists),
    ', YIFY' when a YTS release is also listed, '· SDH' for hearing impaired """
    if not releases:
        return ''

    def kind(name):
        words = set(re.split(r'[\W_]+', name.lower()))
        if words & {'yify', 'yts'}:
            return 'YIFY'
        group = re.search(r'-([A-Za-z0-9]+)(?:\.[A-Za-z]{2,4})*$', name)
        if group and not group.group(1).isdigit():
            return group.group(1)
        if words & {'web', 'webrip', 'webdl'}:
            return 'WEB'
        if words & {'bluray', 'brrip', 'bdrip'}:
            return 'BluRay'
        return ''

    text = kind(releases[0])
    if text != 'YIFY' and any(kind(r) == 'YIFY' for r in releases[1:]):
        text = (text + ', YIFY').strip(', ')
    if set(re.split(r'[\W_]+', ' '.join(releases).lower())) & {'sdh', 'hi'}:
        text = (text + ' · SDH').strip(' ·')
    return text


def matchScore(candidate, release_name):
    """ Prefer a subtitle made for the same kind of release (group, resolution, source), so it is in sync """
    return candidate['rating'] + matchBonus(candidate, release_name)


def matchBonus(candidate, release_name):
    """ How well a subtitle's release names fit ours (0 = nothing in common) """
    ours = set(re.split(r'[\W_]+', release_name.lower()))
    theirs = set(re.split(r'[\W_]+', ' '.join(candidate['releases']).lower()))

    score = 0
    if ours & {'yify', 'yts'} and theirs & {'yify', 'yts'}:
        score += 10
    for group in ({'2160p'}, {'1080p'}, {'720p'}, {'bluray', 'brrip', 'bdrip'}, {'web', 'webrip', 'webdl'}):
        if ours & group and theirs & group:
            score += 3
    return score


config = [{
    'name': 'subtitle',
    'groups': [
        {
            'tab': 'renamer',
            'name': 'subtitle',
            'label': 'Download subtitles',
            'description': 'after rename, from yts-subs.com and the sources you switch on below',
            'options': [
                {
                    'name': 'enabled',
                    'label': 'Search and download subtitles',
                    'default': False,
                    'type': 'enabler',
                },
                {
                    'name': 'languages',
                    'description': ('Comma separated, 2 letter country code.', 'Example: en, nl. See the codes at <a href="http://en.wikipedia.org/wiki/List_of_ISO_639-1_codes" target="_blank">on Wikipedia</a>'),
                },
                {
                    'advanced': True,
                    'name': 'force',
                    'label': 'Force',
                    'description': ('Force download all languages (including embedded).', 'This will also <strong>overwrite</strong> all existing subtitles.'),
                    'default': False,
                    'type': 'bool',
                },
            ] + providers.settingsOptions(),
        },
    ],
}]
