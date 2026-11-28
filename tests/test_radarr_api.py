"""
Tests for couchpotato/core/plugins/radarr_api.py: the Radarr-compatible /api/v3 that Overseerr / Jellyseerr talk to.
The shapes asserted here are the fields Jellyseerr's Radarr client reads (server/api/servarr/radarr.ts):
`id` truthy = already added, `hasFile`, `monitored`, `tmdbId`, POST /movie answering with an `id`.
Run from the repo root:  PYTHONHASHSEED=0 python3 -m unittest discover -s tests
"""
import os
import sys
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.plugins import radarr_api  # noqa: E402
from couchpotato.core.plugins.radarr_api import ApiError, dispatch, parseTerm, profileIntId, radarrMovie  # noqa: E402

MATRIX_INFO = {'tmdb_id': 603, 'imdb': 'tt0133093', 'titles': ['The Matrix'], 'year': 1999, 'released': '1999-03-30',
               'plot': 'Neo.', 'images': {'poster_original': ['https://image.tmdb.org/p.jpg']}}
WANTED = {'_id': 'a1b2c3d4' * 4, 'type': 'movie', 'status': 'active', 'title': 'Arrival', 'profile_id': 'f00dbeef' * 4,
          'identifiers': {'imdb': 'tt2543164'}, 'added': 1795000000,
          'info': {'tmdb_id': 329865, 'titles': ['Arrival'], 'year': 2016, 'released': '2016-11-10'}}
DONE = {'_id': 'deadbeef' * 4, 'type': 'movie', 'status': 'done', 'title': 'The Matrix', 'profile_id': None,
        'identifiers': {'imdb': 'tt0133093'}, 'info': MATRIX_INFO}


class MappingTest(unittest.TestCase):

    def test_profile_id_is_a_stable_int(self):
        self.assertEqual(profileIntId('f00dbeef' * 4), int('f00dbee', 16))
        self.assertEqual(profileIntId('f00dbeef' * 4), profileIntId('f00dbeef' * 4))
        self.assertEqual(profileIntId(None), 0)
        self.assertGreater(profileIntId('not-hex-at-all'), 0)

    def test_terms(self):
        self.assertEqual(parseTerm('tmdb:603'), ('tmdb', 603))
        self.assertEqual(parseTerm('TMDB: 603'), ('tmdb', 603))
        self.assertEqual(parseTerm('imdb:tt0133093'), ('imdb', 'tt0133093'))
        self.assertEqual(parseTerm('tt0133093'), ('imdb', 'tt0133093'))
        self.assertEqual(parseTerm('the matrix'), ('text', 'the matrix'))
        self.assertEqual(parseTerm('tmdb:abc'), (None, None))
        self.assertEqual(parseTerm(''), (None, None))

    def test_not_added_movie_has_no_id(self):
        # Jellyseerr: `if (movie.id)` -> already in Radarr. A lookup of a new movie must answer id 0.
        movie = radarrMovie(MATRIX_INFO)
        self.assertEqual(movie['id'], 0)
        self.assertEqual(movie['tmdbId'], 603)
        self.assertEqual(movie['imdbId'], 'tt0133093')
        self.assertFalse(movie['monitored'])
        self.assertFalse(movie['hasFile'])
        self.assertEqual(movie['images'][0]['coverType'], 'poster')

    def test_wanted_movie_is_monitored_without_file(self):
        movie = radarrMovie(WANTED['info'], WANTED, root_path = '/movies')
        self.assertEqual(movie['id'], 329865)
        self.assertTrue(movie['monitored'])
        self.assertFalse(movie['hasFile'])
        self.assertEqual(movie['qualityProfileId'], profileIntId(WANTED['profile_id']))
        self.assertEqual(movie['path'], os.path.join('/movies', 'Arrival (2016)'))
        self.assertEqual(movie['added'], '2026-11-18T11:06:40Z')

    def test_library_movie_has_file_and_default_profile(self):
        movie = radarrMovie(DONE['info'], DONE, default_profile_id = 'cafe0000' * 4)
        self.assertTrue(movie['hasFile'])
        self.assertTrue(movie['monitored'])
        self.assertEqual(movie['qualityProfileId'], profileIntId('cafe0000' * 4))

    def test_unreleased_is_not_available(self):
        self.assertFalse(radarr_api.isAvailable({'released': '2999-01-01'}))
        self.assertTrue(radarr_api.isAvailable({'released': '1999-03-30'}))
        self.assertTrue(radarr_api.isAvailable({}))
        self.assertFalse(radarr_api.isAvailable({'year': 2999}))

    def test_auth(self):
        self.assertTrue(radarr_api.authorised('abc', 'abc'))
        self.assertFalse(radarr_api.authorised('abd', 'abc'))
        self.assertFalse(radarr_api.authorised(None, 'abc'))
        self.assertFalse(radarr_api.authorised('', ''))


class FakeCore(object):
    """ Records calls; answers like RadarrCore would. """

    def __init__(self):
        self.calls = []

    def systemStatus(self):
        return {'version': '4.0.80', 'urlBase': ''}

    def profiles(self):
        return [{'id': 7, 'name': 'Best'}, {'id': 9, 'name': 'HD'}]

    def rootFolders(self):
        return [{'id': 1, 'path': '/movies'}]

    def movies(self):
        return [radarrMovie(WANTED['info'], WANTED), radarrMovie(DONE['info'], DONE)]

    def movie(self, tmdb):
        return {m['tmdbId']: m for m in self.movies()}.get(tmdb)

    def lookup(self, term):
        self.calls.append(('lookup', term))
        return [radarrMovie(MATRIX_INFO)] if term in ('tmdb:603', 'imdb:tt0133093') else []

    def addMovie(self, body):
        self.calls.append(('add', body))
        return dict(radarrMovie(MATRIX_INFO), id = body['tmdbId'])

    def updateMovie(self, body):
        self.calls.append(('update', body))
        return radarrMovie(MATRIX_INFO)

    def deleteMovie(self, tmdb):
        self.calls.append(('delete', tmdb))

    def command(self, body):
        self.calls.append(('command', body))
        return {'id': 1, 'name': body.get('name')}


class DispatchTest(unittest.TestCase):

    def setUp(self):
        self.core = FakeCore()

    def call(self, method, path, query = None, body = None):
        return dispatch(self.core, method, path, query or {}, body)

    def test_settings_test_calls(self):
        # Jellyseerr's "Test" button: system/status, qualityProfile, rootfolder, tag
        self.assertEqual(self.call('GET', 'system/status')[0], 200)
        self.assertEqual(self.call('GET', 'qualityProfile'), (200, self.core.profiles()))
        self.assertEqual(self.call('GET', 'qualityprofile/9')[1]['name'], 'HD')
        self.assertEqual(self.call('GET', 'rootfolder')[1][0]['path'], '/movies')
        self.assertEqual(self.call('GET', 'tag'), (200, []))

    def test_tags_echo_a_stable_id(self):
        status, tag = self.call('POST', 'tag', body = {'label': 'jellyseerr'})
        self.assertEqual(status, 201)
        self.assertEqual(tag['label'], 'jellyseerr')
        self.assertEqual(tag['id'], self.call('POST', 'tag', body = {'label': 'Jellyseerr'})[1]['id'])
        with self.assertRaises(ApiError):
            self.call('POST', 'tag', body = {})

    def test_queue_is_paged(self):
        status, queue = self.call('GET', 'queue', {'includeEpisode': 'true'})
        self.assertEqual(status, 200)
        self.assertEqual(queue['records'], [])

    def test_movie_list_and_filter(self):
        self.assertEqual(len(self.call('GET', 'movie')[1]), 2)
        only = self.call('GET', 'movie', {'tmdbId': '603'})[1]
        self.assertEqual([m['title'] for m in only], ['The Matrix'])
        self.assertTrue(only[0]['hasFile'])
        self.assertEqual(self.call('GET', 'movie/329865')[1]['title'], 'Arrival')
        with self.assertRaises(ApiError) as e:
            self.call('GET', 'movie/1')
        self.assertEqual(e.exception.status, 404)

    def test_lookup(self):
        status, found = self.call('GET', 'movie/lookup', {'term': 'tmdb:603'})
        self.assertEqual(status, 200)
        self.assertEqual(found[0]['tmdbId'], 603)
        self.assertEqual(self.call('GET', 'movie/lookup/tmdb', {'tmdbId': '603'})[1]['tmdbId'], 603)
        self.assertEqual(self.call('GET', 'movie/lookup', {'term': 'tmdb:1'}), (200, []))

    def test_add_update_delete_command(self):
        body = {'tmdbId': 603, 'qualityProfileId': 7, 'addOptions': {'searchForMovie': True}}
        status, movie = self.call('POST', 'movie', body = body)
        self.assertEqual(status, 201)
        self.assertEqual(movie['id'], 603)  # Jellyseerr fails the request without a truthy id
        self.assertEqual(self.call('PUT', 'movie/603', body = {'monitored': True})[0], 202)
        self.assertEqual(self.core.calls[-1], ('update', {'monitored': True, 'id': 603}))
        self.assertEqual(self.call('DELETE', 'movie/603', {'deleteFiles': 'true'}), (200, {}))
        self.assertIn(('delete', 603), self.core.calls)
        self.assertEqual(self.call('POST', 'command', body = {'name': 'MoviesSearch', 'movieIds': [603]})[0], 201)

    def test_unknown_is_404(self):
        for method, path in (('GET', 'calendar'), ('GET', ''), ('DELETE', 'movie'), ('GET', 'system/backup')):
            with self.assertRaises(ApiError) as e:
                self.call(method, path)
            self.assertEqual(e.exception.status, 404)


class CoreTest(unittest.TestCase):
    """ RadarrCore against fake events and a fake database list. """

    def setUp(self):
        self.events = []
        self.medias = [dict(WANTED), dict(DONE)]
        core = radarr_api.RadarrCore()
        core.medias = lambda: self.medias
        core.defaultProfileId = lambda: 'cafe0000' * 4
        core.rootPath = lambda: '/movies'
        core.profileDocs = lambda: [{'_id': 'f00dbeef' * 4, 'label': 'Best', 'order': 0}]
        self.core = core

        def fire(name, *args, **kwargs):
            self.events.append((name, args, kwargs))
            if name == 'movie.info_by_tmdb':
                return {603: MATRIX_INFO, 157336: {'tmdb_id': 157336, 'imdb': 'tt0816692', 'titles': ['Interstellar'], 'year': 2014},
                        1: {'tmdb_id': 1, 'titles': ['No IMDb']}}.get(kwargs['identifier'], {})
            if name == 'movie.add':
                new = {'_id': '12345678' * 4, 'type': 'movie', 'status': 'active', 'title': 'Interstellar',
                       'profile_id': kwargs['params'].get('profile_id'), 'identifiers': {'imdb': kwargs['params']['identifier']},
                       'info': kwargs['params']['info']}
                self.medias.append(new)
                return new
            if name == 'media.get':
                return {'_id': args[0], 'status': 'active'}

        self._fire, self._async = radarr_api.fireEvent, radarr_api.fireEventAsync
        radarr_api.fireEvent = fire
        radarr_api.fireEventAsync = fire

    def tearDown(self):
        radarr_api.fireEvent, radarr_api.fireEventAsync = self._fire, self._async

    def test_lookup_marks_library_movies(self):
        found = self.core.lookup('tmdb:603')
        self.assertEqual(found[0]['id'], 603)
        self.assertTrue(found[0]['hasFile'])
        new = self.core.lookup('tmdb:157336')
        self.assertEqual(new[0]['id'], 0)

    def test_add_new_movie(self):
        movie = self.core.addMovie({'tmdbId': 157336, 'qualityProfileId': profileIntId('f00dbeef' * 4),
                                    'addOptions': {'searchForMovie': False}})
        self.assertEqual(movie['id'], 157336)
        add = [e for e in self.events if e[0] == 'movie.add'][0][2]
        self.assertEqual(add['params']['identifier'], 'tt0816692')
        self.assertEqual(add['params']['profile_id'], 'f00dbeef' * 4)
        self.assertFalse(add['search_after'])
        self.assertFalse(add['force_readd'])  # never wipe a movie's snatch history

    def test_add_existing_movie_does_not_readd(self):
        movie = self.core.addMovie({'tmdbId': 603})
        self.assertEqual(movie['id'], 603)
        self.assertFalse([e for e in self.events if e[0] == 'movie.add'])

    def test_add_without_imdb_is_a_clear_400(self):
        with self.assertRaises(ApiError) as e:
            self.core.addMovie({'tmdbId': 1})
        self.assertEqual(e.exception.status, 400)

    def test_delete_keeps_library_movies(self):
        self.core.deleteMovie(603)  # downloaded: kept
        self.assertFalse([e for e in self.events if e[0] == 'media.delete'])
        self.core.deleteMovie(329865)  # still wanted: removed from Wanted
        deletes = [e for e in self.events if e[0] == 'media.delete']
        self.assertEqual(deletes[0][1], (WANTED['_id'],))
        self.assertEqual(deletes[0][2]['delete_from'], 'wanted')

    def test_search_command_only_for_wanted(self):
        self.core.command({'name': 'MoviesSearch', 'movieIds': [603, 329865]})
        searches = [e for e in self.events if e[0] == 'movie.searcher.single']
        self.assertEqual(len(searches), 1)
        self.assertEqual(searches[0][1][0]['_id'], WANTED['_id'])


if __name__ == '__main__':
    unittest.main()
