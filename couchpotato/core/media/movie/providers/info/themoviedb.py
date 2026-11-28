import calendar
import random
import time
import traceback
import itertools
from base64 import b64decode as bd

from couchpotato.api import addApiView
from couchpotato.core.event import addEvent, fireEvent
from couchpotato.core.helpers.encoding import toUnicode, ss, tryUrlencode
from couchpotato.core.helpers.variable import tryInt, splitString
from couchpotato.core.logger import CPLog
from couchpotato.core.media.movie.providers.base import MovieProvider
from couchpotato.environment import Env

log = CPLog(__name__)

SUGGEST_LIMIT = 10  # the old API's /suggest/ answered the top 10

autoload = 'TheMovieDb'


class TheMovieDb(MovieProvider):

    http_time_between_calls = .35

    configuration = {
        'images': {
            'secure_base_url': 'https://image.tmdb.org/t/p/',
        },
    }

    ak = ['ZTIyNGZlNGYzZmVjNWY3YjU1NzA2NDFmN2NkM2RmM2E=', 'ZjZiZDY4N2ZmYTYzY2QyODJiNmZmMmM2ODc3ZjI2Njk=']

    languages = [ 'en' ]
    default_language = 'en'

    def __init__(self):
        addEvent('info.search', self.search, priority = 3)
        addEvent('movie.search', self.search, priority = 3)
        addEvent('movie.info', self.getInfo, priority = 3)
        addEvent('movie.info_by_tmdb', self.getInfo)
        addEvent('movie.tmdb_list', self.getListImdbs)
        addEvent('movie.info.release_date', self.getReleaseDate)
        addEvent('movie.is_movie', self.isMovie)
        addEvent('movie.suggest', self.getSuggestions)
        addEvent('app.load', self.config)

        addApiView('movie.trailer', self.trailerView, docs = {
            'desc': 'YouTube trailer for a movie, from TMDB',
            'params': {
                'identifier': {'desc': 'IMDb id (tt...) or TMDB id'},
            },
            'return': {'type': 'object', 'example': """{'success': True, 'video_id': 'FVI84Dfx2-I', 'name': 'Official Trailer'}"""}
        })

    def config(self):

        # Reset invalid key
        if self.conf('api_key') == '9b939aee0aaafc12a65bf448e4af9543':
            self.conf('api_key', '')

        languages = self.getLanguages()

        # languages should never be empty, the first language is the default language used for all the description details
        self.default_language = languages[0]

        # en is always downloaded and it is the fallback
        if 'en' in languages:
            languages.remove('en')

        # default language has a special management
        if self.default_language in languages:
            languages.remove(self.default_language)

        self.languages = languages

        configuration = self.request('configuration')
        if configuration:
            self.configuration = configuration

    def search(self, q, limit = 6):
        """ Find movie by name """

        if self.isDisabled():
            return False

        log.debug('Searching for movie: %s', q)

        raw = None
        try:
            name_year = fireEvent('scanner.name_year', q, single = True)
            raw = self.request('search/movie', {
                'query': name_year.get('name', q),
                'year': name_year.get('year'),
                'search_type': 'ngram' if limit > 1 else 'phrase'
            }, return_key = 'results')
        except:
            log.error('Failed searching TMDB for "%s": %s', (q, traceback.format_exc()))

        results = []
        if raw:
            # TMDB often ranks extras above the film ("wall.e": three featurettes, then WALL-E);
            # keep its order but move direct-to-video items after the real films
            raw = sorted(raw, key = lambda m: bool(m.get('video')))

            try:
                nr = 0

                for movie in raw:
                    parsed_movie = self.parseMovie(movie, extended = False)
                    if parsed_movie:
                        results.append(parsed_movie)

                    nr += 1
                    if nr == limit:
                        break

                log.info('Found: %s', [result['titles'][0] + ' (' + str(result.get('year', 0)) + ')' for result in results])

                return results
            except SyntaxError as e:
                log.error('Failed to parse XML response: %s', e)
                return False

        return results

    def tmdbRating(self, movie):
        """ TMDB's own score [average, votes] for the Search results page, or None with no votes.
        Kept apart from 'rating' (IMDb's, from OMDb): automation compares 'rating' with numbers. """
        votes = tryInt(movie.get('vote_count'))
        try:
            average = round(float(movie.get('vote_average') or 0), 1)
        except (TypeError, ValueError):
            return None
        return [average, votes] if votes > 0 and average > 0 else None

    def getInfo(self, identifier = None, extended = True, **kwargs):

        if not identifier:
            return {}

        result = self.parseMovie({
            'id': identifier
        }, extended = extended)

        return result or {}

    def parseMovie(self, movie, extended = True):

        # Do request, append other items
        movie = self.request('movie/%s' % movie.get('id'), {
            'append_to_response': 'alternative_titles' + (',images,casts' if extended else ''),
            'language': 'en'
        })
        if not movie:
            return

        movie_default = movie if self.default_language == 'en' else self.request('movie/%s' % movie.get('id'), {
            'append_to_response': 'alternative_titles' + (',images,casts' if extended else ''),
			'language': self.default_language
        })

        movie_default = movie_default or movie

        movie_others = [ self.request('movie/%s' % movie.get('id'), {
            'append_to_response': 'alternative_titles' + (',images,casts' if extended else ''),
			'language': language
        }) for language in self.languages] if self.languages else []

        # Images
        poster = self.getImage(movie, type = 'poster', size = 'w154')
        poster_original = self.getImage(movie, type = 'poster', size = 'original')
        backdrop_original = self.getImage(movie, type = 'backdrop', size = 'original')
        extra_thumbs = self.getMultImages(movie, type = 'backdrops', size = 'original') if extended else []

        images = {
            'poster': [poster] if poster else [],
            #'backdrop': [backdrop] if backdrop else [],
            'poster_original': [poster_original] if poster_original else [],
            'backdrop_original': [backdrop_original] if backdrop_original else [],
            'actors': {},
            'extra_thumbs': extra_thumbs
        }

        # Genres
        try:
            genres = [genre.get('name') for genre in movie.get('genres', [])]
        except:
            genres = []

        # 1900 is the same as None
        year = str(movie.get('release_date') or '')[:4]
        if not movie.get('release_date') or year == '1900' or year.lower() == 'none':
            year = None

        # Gather actors data
        actors = {}
        if extended:

            # Full data
            cast = movie.get('casts', {}).get('cast', [])

            for cast_item in cast:
                try:
                    actors[toUnicode(cast_item.get('name'))] = toUnicode(cast_item.get('character'))
                    images['actors'][toUnicode(cast_item.get('name'))] = self.getImage(cast_item, type = 'profile', size = 'original')
                except:
                    log.debug('Error getting cast info for %s: %s', (cast_item, traceback.format_exc()))

        movie_data = {
            'type': 'movie',
            'via_tmdb': True,
            'tmdb_id': movie.get('id'),
            'titles': [toUnicode(movie_default.get('title') or movie.get('title'))],
            'original_title': movie.get('original_title'),
            'images': images,
            'imdb': movie.get('imdb_id'),
            'runtime': movie.get('runtime'),
            'released': str(movie.get('release_date')),
            'year': tryInt(year, None),
            'plot': movie_default.get('overview') or movie.get('overview'),
            'genres': genres,
            'tmdb_rating': self.tmdbRating(movie),
            'collection': getattr(movie.get('belongs_to_collection'), 'name', None),
            'actor_roles': actors
        }

        movie_data = dict((k, v) for k, v in list(movie_data.items()) if v)

        # Add alternative names
        movies = [ movie ] + movie_others if movie == movie_default else [ movie, movie_default ] + movie_others
        movie_titles = [ self.getTitles(movie) for movie in movies ]

        all_titles = sorted(list(itertools.chain.from_iterable(movie_titles)))

        alternate_titles = movie_data['titles']

        for title in all_titles:
            if title and title not in alternate_titles and title.lower() != 'none' and title is not None:
                alternate_titles.append(title)

        movie_data['titles'] = alternate_titles

        return movie_data

    def getImage(self, movie, type = 'poster', size = 'poster'):

        image_url = ''
        try:
            path = movie.get('%s_path' % type)
            if path:
                image_url = '%s%s%s' % (self.configuration['images']['secure_base_url'], size, path)
        except:
            log.debug('Failed getting %s.%s for "%s"', (type, size, ss(str(movie))))

        return image_url

    def getMultImages(self, movie, type = 'backdrops', size = 'original'):

        image_urls = []
        try:
            for image in movie.get('images', {}).get(type, [])[1:5]:
                image_urls.append(self.getImage(image, 'file', size))
        except:
            log.debug('Failed getting %s.%s for "%s"', (type, size, ss(str(movie))))

        return image_urls

    # Best first: an official trailer, then any trailer, then teasers
    trailer_rank = [('Trailer', True), ('Trailer', False), ('Teaser', True), ('Teaser', False)]

    def trailerView(self, identifier = None, **kwargs):
        # The page used to search YouTube itself with a key shared by every CouchPotato
        # install; once that key is over its daily quota every trailer embeds "undefined".
        # TMDB already lists each movie's YouTube videos, under our own key.
        if not identifier or self.isDisabled():
            return {'success': False}

        videos = self.request('movie/%s/videos' % identifier, return_key = 'results') or []
        videos = [v for v in videos if v.get('site') == 'YouTube' and v.get('key')]

        for video_type, official in self.trailer_rank:
            for video in videos:
                if video.get('type') == video_type and bool(video.get('official')) == official:
                    return {'success': True, 'video_id': video['key'], 'name': video.get('name')}

        return {'success': False}

    def getListImdbs(self, path, limit = 20, params = None):
        """ IMDb ids of a TMDB movie list (movie/now_playing, movie/top_rated, ...), in list order """
        imdb_ids = []
        page = 1
        while len(imdb_ids) < limit:
            results = self.request(path, dict(params or {}, page = page), return_key = 'results')
            if not results:
                break

            for movie in results:
                # List entries carry only the TMDB id
                imdb_id = (self.request('movie/%s' % movie.get('id')) or {}).get('imdb_id')
                if imdb_id:
                    imdb_ids.append(imdb_id)
                if len(imdb_ids) >= limit:
                    break

            page += 1

        return imdb_ids

    def getReleaseDate(self, identifier = None):
        """
        Cinema and DVD/digital release dates from TMDB, in the shape the searcher's couldBeReleased() reads.
        Returns {} when TMDB doesn't answer, so a failed lookup never looks like a real "no dates".
        """
        if not identifier or self.isDisabled():
            return {}

        countries = self.request('movie/%s/release_dates' % identifier, return_key = 'results')
        if not isinstance(countries, list):
            log.debug('No release dates from TMDB for %s', identifier)
            return {}

        dates = releaseDates(countries)
        log.debug('Found release dates for %s: %s', (identifier, dates))
        return dates

    def isMovie(self, identifier = None, **kwargs):
        """
        Is this IMDb id a movie? Asks TMDB's /find, which files every IMDb id under movie, TV show, episode, etc.
        Only a definite "TV, not a movie" answers False. An unknown id or a failed lookup answers True, so a gap
        in TMDB never stops a movie being added.
        """
        if not identifier or self.isDisabled():
            return True

        found = self.request('find/%s' % identifier, {'external_source': 'imdb_id'})
        return isMovieResult(found, identifier)

    def tmdbId(self, identifier):
        """ TMDB's own id for an IMDb id, or None """
        found = self.request('find/%s' % identifier, {'external_source': 'imdb_id'})
        if isinstance(found, dict) and found.get('movie_results'):
            return found['movie_results'][0].get('id')

    def getSuggestions(self, movies = None, ignore = None, limit = SUGGEST_LIMIT):
        """
        Movies to suggest, from TMDB's recommendations for every movie in the library. A movie recommended
        for several library movies, and higher up their lists, ranks first. Library and ignored movies are
        left out. Returns full movie info, as movie.info does, like the old API's /suggest/ (top 10).
        """
        if self.isDisabled():
            return []

        library = set(m for m in (movies or []) if m)
        ignore = set(i for i in (ignore or []) if i)

        library_ids = set()
        lists = []
        for identifier in library:
            tmdb_id = self.tmdbId(identifier)
            if not tmdb_id:
                continue
            library_ids.add(tmdb_id)
            results = self.request('movie/%s/recommendations' % tmdb_id, return_key = 'results')
            if isinstance(results, list):
                lists.append(results)

        if not library:
            # Nothing to base it on yet: start from what is popular now
            popular = self.request('movie/popular', return_key = 'results')
            lists = [popular] if isinstance(popular, list) else []

        suggestions = []
        for tmdb_id in rankRecommendations(lists, exclude = library_ids):
            info = self.parseMovie({'id': tmdb_id}, extended = False)
            imdb = (info or {}).get('imdb')
            if not imdb or imdb in library or imdb in ignore:
                continue
            suggestions.append(info)
            if len(suggestions) >= limit:
                break

        log.info('Found %s suggestions from %s library movies, %s ignored', (len(suggestions), len(library), len(ignore)))
        return suggestions

    def request(self, call = '', params = {}, return_key = None):

        params = dict((k, v) for k, v in list(params.items()) if v)
        params = tryUrlencode(params)

        try:
            url = 'https://api.themoviedb.org/3/%s?api_key=%s%s' % (call, self.getApiKey(), '&%s' % params if params else '')
            data = self.getJsonData(url, show_error = False)
        except:
            log.debug('Movie not found: %s, %s', (call, params))
            data = None

        if data and return_key and return_key in data:
            data = data.get(return_key)

        return data

    def isDisabled(self):
        if self.getApiKey() == '':
            log.error('No API key provided.')
            return True
        return False

    def getApiKey(self):
        key = self.conf('api_key')
        return bd(random.choice(self.ak)).decode('utf-8') if key == '' else key

    def getLanguages(self):
        languages = splitString(Env.setting('languages', section = 'core'))
        if len(languages):
            return languages

        return [ 'en' ]

    def getTitles(self, movie):
        # add the title to the list
        title = toUnicode(movie.get('title'))

        titles = [title] if title else []

        # add the original_title to the list
        alternate_title = toUnicode(movie.get('original_title'))

        if alternate_title and alternate_title not in titles:
            titles.append(alternate_title)

        # Add alternative titles
        alternate_titles = movie.get('alternative_titles', {}).get('titles', [])

        for alt in alternate_titles:
            alt_name = toUnicode(alt.get('title'))
            if alt_name and alt_name not in titles and alt_name.lower() != 'none' and alt_name is not None:
                titles.append(alt_name)

        return titles;


config = [{
    'name': 'themoviedb',
    'groups': [
        {
            'tab': 'providers',
            'name': 'tmdb',
            'label': 'TheMovieDB',
            'hidden': True,
            'description': 'Used for all calls to TheMovieDB.',
            'options': [
                {
                    'name': 'api_key',
                    'default': '',
                    'label': 'Api Key',
                },
            ],
        },
    ],
}]


# TMDB release types: https://developer.themoviedb.org/reference/movie-release-dates
THEATRICAL = (3,)
HOME_RELEASE = (4, 5)  # digital, physical


def rankRecommendations(lists, exclude = None):
    """
    TMDB ids from several recommendation lists, best first. Each list gives its first entry 20 points,
    its second 19, and so on, and the points add up across lists, so a movie recommended for many
    library movies wins. Ties keep the order they were first seen in.
    """
    exclude = exclude or set()
    scores = {}
    order = []
    for results in lists:
        for rank, movie in enumerate(results or []):
            tmdb_id = movie.get('id') if isinstance(movie, dict) else None
            if not tmdb_id or tmdb_id in exclude:
                continue
            if tmdb_id not in scores:
                scores[tmdb_id] = 0
                order.append(tmdb_id)
            scores[tmdb_id] += max(20 - rank, 1)

    return sorted(order, key = lambda i: -scores[i])


TV_RESULTS = ('tv_results', 'tv_episode_results', 'tv_season_results')


def isMovieResult(found, identifier = None):
    """ Read a TMDB /find answer: False only when it lists TV and no movie """
    if not isinstance(found, dict) or 'movie_results' not in found:
        log.debug('TMDB could not say if %s is a movie, assuming it is', identifier)
        return True

    if found.get('movie_results'):
        return True

    if any(found.get(key) for key in TV_RESULTS):
        log.info('%s is a TV show on TMDB, not a movie', identifier)
        return False

    return True


def releaseDates(countries, now = None):
    """
    Reduce TMDB's per-country release dates to {'theater', 'dvd', 'bluray', 'expires'} unix timestamps.
    Each date is the earliest US release of that type, otherwise the earliest anywhere; 0 means unknown.
    """
    now = int(now or time.time())

    def earliest(types):
        found = {}
        for country in countries:
            for release in country.get('release_dates') or []:
                stamp = parseDate(release.get('release_date'))
                if release.get('type') in types and stamp:
                    code = country.get('iso_3166_1')
                    found[code] = min(found.get(code, stamp), stamp)
        if 'US' in found:
            return found['US']
        return min(found.values()) if found else 0

    theater = earliest(THEATRICAL)
    dvd = earliest(HOME_RELEASE)

    # Out on disc/digital for a while, or long out in cinemas: these dates won't change, check again in 3 weeks.
    # An unknown date (0) is never "old", or a movie with no dates yet would wait 3 weeks to be checked again.
    settled = (dvd and dvd < now - 604800 * 2 and theater and theater < now) or (theater and theater < now - 31449600 * 4)

    return {
        'theater': theater,
        'dvd': dvd,
        'bluray': False,  # TMDB's physical type doesn't say whether it is a Blu-ray
        'expires': now + (604800 * 3 if settled else 259200),
    }


def parseDate(value):
    try:
        return calendar.timegm(time.strptime((value or '')[:10], '%Y-%m-%d'))
    except ValueError:
        return 0
