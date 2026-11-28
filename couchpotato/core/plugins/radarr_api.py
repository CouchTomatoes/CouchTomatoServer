"""
A Radarr-compatible API (a subset of Radarr's /api/v3), so request apps (Overseerr, Jellyseerr, Seerr) can use
CouchTomato as their "Radarr server": a movie requested there lands in Wanted here.

In the request app: Settings -> Services -> Add Radarr Server. Hostname/port = CouchTomato's, API key = CouchTomato's
API key (Settings -> General -> Advanced), URL base = CouchTomato's url_base (empty unless you set one).

Mapping (CouchTomato has no Radarr ids):
- A movie's Radarr id is its TMDB id: an int, stable, unique, and the request apps key on TMDB anyway.
- A quality profile's id is an int made from its database id (stable across restarts and re-orders).
- Wanted ('active') = monitored, no file. Library ('done') = monitored, has file.
- One root folder: the renamer's "To" folder. A movie's folder is always chosen by the renamer, so the folder sent
  with a request is ignored.
- DELETE removes a movie only while it is still Wanted. A downloaded movie is kept and no file is ever deleted,
  even when the request app asks for deleteFiles (its "Remove from Radarr" button).

The endpoints are the ones Jellyseerr's Radarr client calls (server/api/servarr/radarr.ts + base.ts):
system/status, qualityProfile, rootfolder, tag, queue, movie (list, ?tmdbId=, /{id}, lookup?term=tmdb:N),
POST/PUT/DELETE movie, POST command (MoviesSearch, RefreshMonitoredDownloads).
"""
import hmac
import json
import os
import shutil
import time
import traceback
import zlib
from datetime import datetime, timezone

from couchpotato import get_db
from couchpotato.core.event import fireEvent, fireEventAsync
from couchpotato.core.helpers.variable import getImdb, tryInt
from couchpotato.core.logger import CPLog
from couchpotato.core.plugins.base import Plugin
from couchpotato.environment import Env
from tornado.ioloop import IOLoop
from tornado.web import RequestHandler

log = CPLog(__name__)

autoload = 'RadarrApi'

ROOT_FOLDER_ID = 1


# ---------------------------------------------------------------- pure mapping (tested in tests/test_radarr_api.py)

def profileIntId(profile_id):
    """ Radarr wants int ids; ours are 32-hex database ids. The first 7 hex digits fit a JS-safe int and stay put. """
    if not profile_id:
        return 0
    try:
        return int(str(profile_id)[:7], 16) or 1
    except ValueError:
        return (zlib.crc32(str(profile_id).encode('utf-8')) & 0x7fffffff) or 1


def tagIntId(label):
    return (zlib.crc32(str(label).strip().lower().encode('utf-8')) & 0x7fffffff) or 1


def parseTerm(term):
    """ movie/lookup?term= -> ('tmdb', 603) | ('imdb', 'tt0133093') | ('text', 'the matrix') | (None, None) """
    term = (term or '').strip()
    if not term:
        return None, None
    low = term.lower()
    if low.startswith('tmdb:'):
        tmdb = tryInt(term[5:].strip())
        return ('tmdb', tmdb) if tmdb > 0 else (None, None)
    if low.startswith('imdb:'):
        imdb = getImdb(term[5:].strip())
        return ('imdb', imdb) if imdb else (None, None)
    imdb = getImdb(term)
    if imdb and imdb == term:
        return 'imdb', imdb
    return 'text', term


def isoTime(timestamp):
    if not timestamp:
        return '0001-01-01T00:00:00Z'
    return datetime.fromtimestamp(int(timestamp), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def tmdbIdOf(media_or_info):
    info = media_or_info.get('info', media_or_info) if isinstance(media_or_info, dict) else {}
    return tryInt((info or {}).get('tmdb_id'))


def imdbIdOf(media_or_info):
    if not isinstance(media_or_info, dict):
        return None
    imdb = (media_or_info.get('identifiers') or {}).get('imdb')
    if not imdb:
        imdb = (media_or_info.get('info') or media_or_info).get('imdb')
    return getImdb(imdb) if imdb else None


def isAvailable(info, now = None):
    """ Radarr's "considered available": released. No date known -> True, so a search is never held back. """
    now = now or time.time()
    released = str(info.get('released') or '')
    try:
        return datetime.strptime(released[:10], '%Y-%m-%d').replace(tzinfo = timezone.utc).timestamp() <= now
    except ValueError:
        year = tryInt(info.get('year'))
        return not year or year <= datetime.fromtimestamp(now, timezone.utc).year


def radarrMovie(info, media = None, default_profile_id = None, root_path = ''):
    """
    One movie in Radarr's shape. `info` = CouchTomato movie info (media['info'] or a movie.info result).
    `media` = the database document when the movie is in CouchTomato (Wanted or library), else None:
    then the movie has no id (0), which is how a request app tells "not added yet".
    """
    info = info or {}
    tmdb = tmdbIdOf(info) or (tmdbIdOf(media) if media else 0)
    titles = info.get('titles') or []
    title = (media or {}).get('title') or (titles[0] if titles else '') or info.get('original_title') or ''
    year = tryInt(info.get('year'))
    status = (media or {}).get('status')
    has_file = status == 'done'
    profile_id = profileIntId((media or {}).get('profile_id') or default_profile_id)
    folder = '%s (%s)' % (title, year) if year else title
    images = []
    for cover_type, key in (('poster', 'poster_original'), ('fanart', 'backdrop_original')):
        urls = (info.get('images') or {}).get(key) or (info.get('images') or {}).get('poster' if cover_type == 'poster' else key) or []
        if urls:
            images.append({'coverType': cover_type, 'url': urls[0], 'remoteUrl': urls[0]})

    movie = {
        'id': tmdb if media else 0,
        'title': title,
        'originalTitle': info.get('original_title') or title,
        'sortTitle': title.lower(),
        'year': year,
        'tmdbId': tmdb,
        'imdbId': imdbIdOf(media) if media else (getImdb(info.get('imdb')) if info.get('imdb') else None) or '',
        'titleSlug': str(tmdb),
        'overview': info.get('plot') or '',
        'runtime': tryInt(info.get('runtime')),
        'genres': info.get('genres') or [],
        'images': images,
        'status': 'released' if isAvailable(info) else 'announced',
        'isAvailable': isAvailable(info),
        'minimumAvailability': 'released',
        'monitored': bool(media),
        'hasFile': has_file,
        'sizeOnDisk': 0,
        'qualityProfileId': profile_id,
        'profileId': profile_id,
        'folderName': folder,
        'path': os.path.join(root_path, folder) if root_path and folder else folder,
        'rootFolderPath': root_path,
        'added': isoTime((media or {}).get('added')) if media else '0001-01-01T00:00:00Z',
        'tags': [],
        'ratings': {},
    }
    if info.get('tmdb_rating'):
        movie['ratings'] = {'tmdb': {'value': info['tmdb_rating'][0], 'votes': info['tmdb_rating'][1], 'type': 'user'}}
    return movie


def libraryIndex(medias):
    """ {tmdb id: media} and {imdb id: media} for the movies in CouchTomato """
    by_tmdb, by_imdb = {}, {}
    for media in medias:
        if media.get('type', 'movie') != 'movie':
            continue
        tmdb = tmdbIdOf(media)
        if tmdb:
            by_tmdb[tmdb] = media
        imdb = imdbIdOf(media)
        if imdb:
            by_imdb[imdb] = media
    return by_tmdb, by_imdb


def inLibrary(info, by_tmdb, by_imdb):
    return by_tmdb.get(tmdbIdOf(info)) or (by_imdb.get(getImdb(info.get('imdb'))) if info.get('imdb') else None)


class ApiError(Exception):
    def __init__(self, status, message):
        super(ApiError, self).__init__(message)
        self.status = status
        self.message = message


def emptyQueue():
    return {'page': 1, 'pageSize': 10, 'sortKey': 'timeleft', 'sortDirection': 'ascending', 'totalRecords': 0, 'records': []}


def dispatch(core, method, path, query, body):
    """
    One request -> (http status, json data). `core` does the CouchTomato work (RadarrCore below, a fake in tests).
    `path` is what follows /api/v3/, `query` a dict of single values.
    """
    parts = [p for p in path.strip('/').split('/') if p]
    if not parts:
        raise ApiError(404, 'Not found')
    head = parts[0].lower()
    rest = parts[1:]

    if head == 'system' and rest == ['status'] and method == 'GET':
        return 200, core.systemStatus()

    if head == 'qualityprofile' and method == 'GET':
        profiles = core.profiles()
        if rest:
            wanted = tryInt(rest[0])
            match = [p for p in profiles if p['id'] == wanted]
            if not match:
                raise ApiError(404, 'Quality profile not found')
            return 200, match[0]
        return 200, profiles

    if head == 'rootfolder' and method == 'GET':
        return 200, core.rootFolders()

    if head == 'tag':
        if method == 'GET':
            return 200, []
        if method in ('POST', 'PUT'):
            label = str((body or {}).get('label') or '').strip()
            if not label:
                raise ApiError(400, 'A tag needs a label')
            return (201 if method == 'POST' else 202), {'id': tagIntId(label), 'label': label}

    if head == 'queue' and method == 'GET':
        return 200, emptyQueue()

    if head == 'command' and method == 'POST':
        return 201, core.command(body or {})

    if head == 'movie':
        if rest and rest[0].lower() == 'lookup' and method == 'GET':
            if len(rest) > 1 and rest[1].lower() == 'tmdb':
                found = core.lookup('tmdb:%s' % query.get('tmdbId', ''))
                if not found:
                    raise ApiError(404, 'Movie not found')
                return 200, found[0]
            if len(rest) > 1 and rest[1].lower() == 'imdb':
                found = core.lookup('imdb:%s' % query.get('imdbId', ''))
                if not found:
                    raise ApiError(404, 'Movie not found')
                return 200, found[0]
            return 200, core.lookup(query.get('term', ''))

        if not rest:
            if method == 'GET':
                movies = core.movies()
                if query.get('tmdbId'):
                    tmdb = tryInt(query.get('tmdbId'))
                    movies = [m for m in movies if m['tmdbId'] == tmdb]
                return 200, movies
            if method == 'POST':
                return 201, core.addMovie(body or {})
            if method == 'PUT':
                return 202, core.updateMovie(body or {})

        if len(rest) == 1:
            tmdb = tryInt(rest[0])
            if method == 'GET':
                movie = core.movie(tmdb)
                if not movie:
                    raise ApiError(404, 'Movie not found')
                return 200, movie
            if method == 'PUT':
                body = dict(body or {})
                body.setdefault('id', tmdb)
                return 202, core.updateMovie(body)
            if method == 'DELETE':
                core.deleteMovie(tmdb)
                return 200, {}

    raise ApiError(404, 'CouchTomato does not support %s /api/v3/%s' % (method, path))


# ---------------------------------------------------------------- CouchTomato side

class RadarrCore(object):
    """ The CouchTomato work behind each endpoint (events + database). """

    def systemStatus(self):
        try:
            import version
            ver = version.VERSION or '4.0.0'
        except Exception:
            ver = '4.0.0'
        return {
            'appName': 'CouchTomato',
            'instanceName': 'CouchTomato',
            'version': str(ver).lstrip('v'),
            'buildTime': isoTime(time.time()),
            'isDebug': False,
            'isProduction': True,
            'isAdmin': False,
            'isUserInteractive': False,
            'startupPath': Env.get('app_dir') or '',
            'appData': Env.get('data_dir') or '',
            'osName': os.name,
            'isDocker': os.path.exists('/.dockerenv'),
            'isLinux': os.name == 'posix',
            'isWindows': os.name == 'nt',
            'mode': 'console',
            'branch': 'main',
            'authentication': 'none',
            'urlBase': (Env.get('web_base') or '/').rstrip('/'),
            'runtimeName': 'python',
        }

    def profileDocs(self):
        return fireEvent('profile.all', single = True) or []

    def profiles(self):
        out = []
        for profile in sorted(self.profileDocs(), key = lambda p: tryInt(p.get('order'), 999)):
            out.append({'id': profileIntId(profile.get('_id')), 'name': profile.get('label') or 'Profile',
                        'upgradeAllowed': False, 'cutoff': 0, 'items': []})
        return out

    def profileIdFromInt(self, int_id):
        int_id = tryInt(int_id)
        for profile in self.profileDocs():
            if profileIntId(profile.get('_id')) == int_id:
                return profile.get('_id')
        return None

    def defaultProfileId(self):
        try:
            return (fireEvent('profile.default', single = True) or {}).get('_id')
        except Exception:
            return None

    def rootPath(self):
        try:
            return Env.setting('to', section = 'renamer') or ''
        except Exception:
            return ''

    def rootFolders(self):
        path = self.rootPath()
        free = total = 0
        if path and os.path.isdir(path):
            try:
                usage = shutil.disk_usage(path)
                free, total = usage.free, usage.total
            except OSError:
                pass
        return [{'id': ROOT_FOLDER_ID, 'path': path or 'CouchTomato (set Settings -> Renamer -> To)', 'accessible': bool(path),
                 'freeSpace': free, 'totalSpace': total, 'unmappedFolders': []}]

    def medias(self):
        db = get_db()
        return [x['doc'] for x in db.all('media', with_doc = True) if x['doc'].get('type', 'movie') == 'movie']

    def toRadarr(self, media):
        return radarrMovie(media.get('info') or {}, media, self.defaultProfileId(), self.rootPath())

    def movies(self):
        return [self.toRadarr(m) for m in self.medias() if tmdbIdOf(m)]

    def findMedia(self, tmdb):
        by_tmdb, _ = libraryIndex(self.medias())
        return by_tmdb.get(tryInt(tmdb))

    def movie(self, tmdb):
        media = self.findMedia(tmdb)
        return self.toRadarr(media) if media else None

    def infoForTmdb(self, tmdb):
        return fireEvent('movie.info_by_tmdb', identifier = tmdb, extended = False, merge = True) or {}

    def lookup(self, term):
        kind, value = parseTerm(term)
        if kind == 'tmdb':
            infos = [self.infoForTmdb(value)]
        elif kind == 'imdb':
            infos = [fireEvent('movie.info', identifier = value, extended = False, merge = True) or {}]
        elif kind == 'text':
            infos = fireEvent('movie.search', q = value, merge = True) or []
        else:
            infos = []
        by_tmdb, by_imdb = libraryIndex(self.medias())
        default_profile, root = self.defaultProfileId(), self.rootPath()
        out = []
        for info in infos:
            if not info or not tmdbIdOf(info):
                continue
            media = inLibrary(info, by_tmdb, by_imdb)
            out.append(radarrMovie(media.get('info') or info if media else info, media, default_profile, root))
            if media and not tmdbIdOf(media):
                out[-1]['id'] = out[-1]['tmdbId'] = tmdbIdOf(info)
        return out

    def addMovie(self, body):
        tmdb = tryInt(body.get('tmdbId'))
        if not tmdb:
            raise ApiError(400, 'tmdbId is required')

        info = self.infoForTmdb(tmdb)
        imdb = getImdb(info.get('imdb')) if info.get('imdb') else None
        if not imdb:
            raise ApiError(400, 'TMDB has no IMDb id for movie %s, CouchTomato needs one' % tmdb)

        existing = self.findMedia(tmdb)
        if not existing:
            _, by_imdb = libraryIndex(self.medias())
            existing = by_imdb.get(imdb)
        if existing:
            return self.toRadarr(existing)

        profile_id = self.profileIdFromInt(body.get('qualityProfileId') or body.get('profileId'))
        search = bool((body.get('addOptions') or {}).get('searchForMovie', True))
        params = {'identifier': imdb, 'info': info}
        if profile_id:
            params['profile_id'] = profile_id
        if body.get('title'):
            params['title'] = body.get('title')

        added = fireEvent('movie.add', params = params, force_readd = False, search_after = search, single = True)
        if not added:
            raise ApiError(400, 'CouchTomato could not add movie %s' % tmdb)
        log.info('Radarr API: added "%s" (tmdb %s) to Wanted%s', (added.get('title'), tmdb, ', searching now' if search else ''))

        media = self.findMedia(tmdb) or added
        movie = self.toRadarr(media)
        movie['id'] = movie['tmdbId'] = tmdb
        return movie

    def updateMovie(self, body):
        tmdb = tryInt(body.get('tmdbId') or body.get('id'))
        media = self.findMedia(tmdb)
        if not media:
            return self.addMovie(dict(body, tmdbId = tmdb))

        profile_id = self.profileIdFromInt(body.get('qualityProfileId') or body.get('profileId'))
        if profile_id and media.get('status') == 'active' and profile_id != media.get('profile_id'):
            db = get_db()
            media['profile_id'] = profile_id
            db.update(media)
        return self.toRadarr(media)

    def deleteMovie(self, tmdb):
        media = self.findMedia(tmdb)
        if not media:
            raise ApiError(404, 'Movie not found')
        if media.get('status') == 'active':
            fireEvent('media.delete', media['_id'], delete_from = 'wanted', single = True)
            log.info('Radarr API: removed "%s" from Wanted', media.get('title'))
        else:
            log.info('Radarr API: asked to remove "%s", kept: it is in the library (no file is ever deleted from here)', media.get('title'))

    def command(self, body):
        name = str(body.get('name') or '')
        if name == 'MoviesSearch':
            for tmdb in body.get('movieIds') or []:
                media = self.findMedia(tmdb)
                if media and media.get('status') == 'active':
                    full = fireEvent('media.get', media['_id'], single = True)
                    if full:
                        fireEventAsync('movie.searcher.single', full, manual = True)
        return {'id': int(time.time()) & 0x7fffffff, 'name': name, 'commandName': name, 'status': 'queued',
                'queued': isoTime(time.time()), 'trigger': 'manual'}


def authorised(request_key, api_key):
    return bool(request_key) and bool(api_key) and hmac.compare_digest(str(request_key), str(api_key))


class RadarrHandler(RequestHandler):

    core = None

    def check_xsrf_cookie(self):
        pass

    async def handle(self, method, path):
        key = self.request.headers.get('X-Api-Key') or self.get_argument('apikey', None) or self.get_argument('apiKey', None)
        if not authorised(key, Env.setting('api_key')):
            return self.reply(401, {'message': 'Unauthorized'})

        query = dict((k, self.get_argument(k)) for k in self.request.arguments)
        body = {}
        if self.request.body:
            try:
                body = json.loads(self.request.body.decode('utf-8'))
            except (ValueError, UnicodeDecodeError):
                return self.reply(400, {'message': 'Body is not JSON'})

        def work():
            try:
                return dispatch(self.core, method, path, query, body)
            except ApiError as e:
                return e.status, {'message': e.message}
            except Exception:
                log.error('Radarr API %s /api/v3/%s failed: %s', (method, path, traceback.format_exc()))
                return 500, {'message': 'CouchTomato failed doing this, see its log'}

        # Lookups call TMDB and adds write the database: keep that off Tornado's loop thread
        status, data = await IOLoop.current().run_in_executor(None, work)
        self.reply(status, data)

    def reply(self, status, data):
        self.set_status(status)
        self.set_header('Content-Type', 'application/json; charset=utf-8')
        self.finish(json.dumps(data))

    async def get(self, path):
        await self.handle('GET', path)

    async def post(self, path):
        await self.handle('POST', path)

    async def put(self, path):
        await self.handle('PUT', path)

    async def delete(self, path):
        await self.handle('DELETE', path)


class RadarrApi(Plugin):

    def __init__(self):
        RadarrHandler.core = RadarrCore()
        app = Env.get('app')
        if app:
            # Registered during loader.run(), so before the /api/<key>/ and web catch-alls in runner.py
            app.add_handlers('.*$', [(r'%sapi/v3/(.*)' % Env.get('web_base'), RadarrHandler)])
