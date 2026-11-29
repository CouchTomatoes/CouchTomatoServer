"""
The subtitle sources Settings -> Subtitles can switch on (board #47). yts-subs.com is the default and the only one
on out of the box; the rest are the services CouchPotato used (via subliminal), each opt-in.

A provider finds rows for one movie in one language and turns a row id into .srt bytes:

    rows(plugin, movie, lang) -> [{'slug', 'rating', 'releases', 'language', 'code', 'uploader'}]
    fetch(plugin, row_id)     -> bytes of the .srt (or None)

`movie` = {'imdb': 'tt…', 'title': …, 'year': …}. The plugin passes itself so providers use its urlopen/getCache
(rate limits, host failure counting, FlareSolverr) and its settings. A row's `slug` is "<provider>:<id>" for every
provider except yts-subs, whose bare slugs are already stored in people's databases (media.subtitle_choice).

State of each site, checked 2026-11-28 from the Mac and the Pi4:
- yts-subs.com, OpenSubtitles.com (REST, needs an account + API key), Wizdom (Hebrew): working.
- SubsWiki: up, but behind a JavaScript bot check that FlareSolverr does not pass.
- TheSubDB (api.thesubdb.com) and Subscenter (cinemast.org; subscenter.org is a parked domain): gone from DNS.
- Addic7ed, TVsubtitles, BierDopje, Subtitulos: TV shows only, never searched for a movie.
"""
import io
import json
import re
import traceback
import zipfile

from couchpotato.core.logger import CPLog

log = CPLog(__name__)


class Provider(object):
    key = ''
    label = ''
    site = ''
    default = False
    movies = True
    languages = None  # None = any language
    note = ''  # shown in Settings
    account = []  # extra settings this provider needs: [(name, label, type)]

    def handles(self, lang):
        return self.movies and (self.languages is None or lang in self.languages)

    def ready(self, plugin):
        """ None when it can run, else why not (missing account details, ...) """
        for name, label, kind in self.account:
            if not plugin.conf('%s_%s' % (self.key, name)):
                return '%s needs a %s in Settings -> Subtitles' % (self.label, label.lower())
        return None

    def rows(self, plugin, movie, lang):
        return []

    def fetch(self, plugin, row_id):
        return None


class YtsSubs(Provider):
    key = 'yts_subs'
    label = 'yts-subs.com'
    site = 'https://yts-subs.com'
    default = True
    note = 'No account. Timed for the YIFY/YTS releases this app mostly downloads.'

    search_url = 'https://yts-subs.com/movie-imdb/%s'
    download_url = 'https://subtitles.yts-subs.com/subtitles/%s.zip'

    def rows(self, plugin, movie, lang):
        from couchpotato.core.plugins.subtitle import parseSubtitles, pageText
        page = self.page(plugin, movie['imdb'])
        return parseSubtitles(pageText(page), lang) if page is not None else None

    def page(self, plugin, identifier):
        try:
            return plugin.getCache('yts-subs.%s' % identifier, self.search_url % identifier, show_error = False)
        except Exception as e:
            # 404 = yts-subs has no page for this movie yet (common for new releases)
            log.info('No subtitle page on yts-subs for %s: %s', (identifier, e))
            return None

    def fetch(self, plugin, row_id):
        return extractSrt(plugin.urlopen(self.download_url % row_id, show_error = False))


class OpenSubtitlesCom(Provider):
    """ opensubtitles.com REST API. Searching is open; a download needs an API key (free, from
    opensubtitles.com/consumers) and a user login, and each account has a daily download allowance. The old
    opensubtitles.org XML-RPC API subliminal used answers 403. """
    key = 'opensubtitles'
    label = 'OpenSubtitles.com'
    site = 'https://www.opensubtitles.com'
    note = 'Needs a free opensubtitles.com account and an API key (opensubtitles.com/consumers). Downloads per day are limited by your account.'
    account = [('username', 'Username', 'string'), ('password', 'Password', 'password'), ('api_key', 'API key', 'password')]

    api = 'https://api.opensubtitles.com/api/v1'
    token = None

    def headers(self, plugin, auth = False):
        h = {'Api-Key': plugin.conf('opensubtitles_api_key'), 'User-Agent': 'CouchTomato v4',
             'Accept': 'application/json', 'Content-Type': 'application/json'}
        if auth:
            h['Authorization'] = 'Bearer %s' % self.login(plugin)
        return h

    def login(self, plugin):
        if not self.token:
            reply = json.loads(plugin.urlopen('%s/login' % self.api, headers = self.headers(plugin), show_error = False,
                                              data = json.dumps({'username': plugin.conf('opensubtitles_username'),
                                                                 'password': plugin.conf('opensubtitles_password')})))
            self.token = reply['token']
        return self.token

    def rows(self, plugin, movie, lang):
        imdb = re.sub(r'\D', '', movie.get('imdb') or '').lstrip('0')
        if not imdb:
            return []
        data = plugin.urlopen('%s/subtitles?imdb_id=%s&languages=%s' % (self.api, imdb, lang),
                              headers = self.headers(plugin), show_error = False)
        return parseOpenSubtitles(data, lang)

    def fetch(self, plugin, row_id):
        try:
            reply = plugin.urlopen('%s/download' % self.api, headers = self.headers(plugin, auth = True),
                                   data = json.dumps({'file_id': int(row_id)}), show_error = False)
        except Exception:
            self.token = None  # an expired token: log in again next time
            raise
        link = json.loads(reply).get('link')
        return plugin.urlopen(link, show_error = False) if link else None


class Wizdom(Provider):
    key = 'wizdom'
    label = 'Wizdom'
    site = 'https://wizdom.xyz'
    languages = ('he',)
    note = 'Hebrew only. No account.'

    def rows(self, plugin, movie, lang):
        data = plugin.urlopen('%s/api/releases/%s' % (self.site, movie['imdb']), show_error = False)
        return parseWizdom(data)

    def fetch(self, plugin, row_id):
        return extractSrt(plugin.urlopen('%s/api/files/sub/%s' % (self.site, row_id), show_error = False))


class Offline(Provider):
    """ A service CouchPotato used that is not reachable for this app today; switching it on logs why it found
    nothing instead of failing silently. Kept listed: removing a provider is his decision (board #47). """
    why = ''

    def rows(self, plugin, movie, lang):
        log.info('%s: %s', (self.label, self.why))
        return []


class SubsWiki(Offline):
    key = 'subswiki'
    label = 'SubsWiki'
    site = 'https://www.subswiki.com'
    note = 'Site blocks automated access (a JavaScript check, not passed by FlareSolverr). Checked 2026-11-28.'
    why = 'the site answers apps with a JavaScript bot check, so no subtitles can be read'


class TheSubDB(Offline):
    key = 'thesubdb'
    label = 'TheSubDB'
    site = 'http://thesubdb.com'
    note = 'Offline: api.thesubdb.com no longer exists. Checked 2026-11-28.'
    why = 'api.thesubdb.com no longer exists'


class Subscenter(Offline):
    key = 'subscenter'
    label = 'Subscenter'
    site = 'http://www.subscenter.org'
    languages = ('he',)
    note = 'Hebrew. Offline: cinemast.org is gone and subscenter.org is a parked domain. Checked 2026-11-28.'
    why = 'cinemast.org is gone and subscenter.org is a parked domain'


class TvOnly(Provider):
    movies = False
    note = '*supported for TV shows'


class Addic7ed(TvOnly):
    key = 'addic7ed'
    label = 'Addic7ed'
    site = 'https://www.addic7ed.com'


class TvSubtitles(TvOnly):
    key = 'tvsubtitles'
    label = 'TVsubtitles'
    site = 'http://www.tvsubtitles.net'


class BierDopje(TvOnly):
    key = 'bierdopje'
    label = 'BierDopje'
    site = 'http://www.bierdopje.com'


class Subtitulos(TvOnly):
    key = 'subtitulos'
    label = 'Subtitulos'
    site = 'http://www.subtitulos.es'


# Search order: yts-subs first, so a setup that only has it behaves exactly as before
PROVIDERS = [YtsSubs(), OpenSubtitlesCom(), Wizdom(), SubsWiki(), TheSubDB(), Subscenter(),
             Addic7ed(), TvSubtitles(), BierDopje(), Subtitulos()]
BY_KEY = dict((p.key, p) for p in PROVIDERS)


def splitSlug(slug):
    """ (provider, id) for a stored subtitle choice; a bare slug is a yts-subs one """
    if slug and ':' in slug:
        key, row_id = slug.split(':', 1)
        return BY_KEY.get(key), row_id
    return BY_KEY['yts_subs'], slug


def parseOpenSubtitles(data, lang):
    rows = []
    for item in (json.loads(data) or {}).get('data') or []:
        a = item.get('attributes') or {}
        files = a.get('files') or []
        if len(files) != 1 or (a.get('language') or '').split('-')[0] != lang:
            continue  # multi-CD subtitles can't be one .srt next to one file
        release = a.get('release') or files[0].get('file_name') or ''
        rows.append({
            'slug': 'opensubtitles:%s' % files[0]['file_id'],
            # downloads say more than the 0-10 rating most rows leave at 0
            'rating': int(round(float(a.get('ratings') or 0))) + min(int(a.get('download_count') or 0) // 1000, 10),
            'releases': [release] + (['SDH'] if a.get('hearing_impaired') else []),
            'language': a.get('language'),
            'code': lang,
            'uploader': ((a.get('uploader') or {}).get('name') or ''),
        })
    return rows


def parseWizdom(data):
    rows = []
    for sub in (json.loads(data) or {}).get('subs') or []:
        rows.append({
            'slug': 'wizdom:%s' % sub['id'],
            'rating': 0,
            'releases': [sub.get('version') or ''],
            'language': 'Hebrew',
            'code': 'he',
            'uploader': sub.get('uploader') or '',
        })
    return rows


def extractSrt(data):
    """ The largest .srt inside a subtitle zip; a plain .srt (not a zip) is returned as is """
    if not data:
        return None
    if not data.startswith(b'PK'):
        return data if b'-->' in data[:4096] else None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        srts = [i for i in z.infolist() if i.filename.lower().endswith('.srt')]
        if not srts:
            return None
        return z.read(max(srts, key = lambda i: i.file_size))


def settingsOptions():
    """ The Settings -> Subtitles switches, one per provider, plus their account fields """
    options = []
    for p in PROVIDERS:
        shown = p.label.replace('.com', '').replace('yts-subs', 'YTS subs')  # the page title-cases labels
        options.append({
            'name': p.key,
            'label': shown,
            'default': p.default,
            'type': 'bool',
            'description': '<a href="%s" target="_blank">%s</a> %s' % (p.site, p.site.split('//')[-1], p.note),
        })
        for name, label, kind in p.account:
            options.append({'name': '%s_%s' % (p.key, name), 'label': '%s %s' % (shown, label), 'type': kind})
    return options


def safeRows(provider, plugin, movie, lang):
    """ rows() that never raises: None when the site could not be read """
    why = provider.ready(plugin)
    if why:
        log.info('Skipping %s: %s', (provider.label, why))
        return []
    try:
        return provider.rows(plugin, movie, lang)
    except Exception:
        log.info('%s search failed for %s: %s', (provider.label, movie.get('imdb'), traceback.format_exc()))
        return None
