"""CouchTomato is standalone (card #31): no code calls the CouchPotato API, and its setting is gone.

Every event the API answered has a replacement, checked here by name so a removal can't silently drop one:
  movie.info / movie.search / info.search   -> TheMovieDb (+ OMDb, fanart.tv)
  movie.is_movie, movie.info.release_date   -> TheMovieDb (PR #16)
  movie.suggest                             -> TheMovieDb (PR #17)
  release.validate (scene check)            -> plugins/scenecheck.py
  cp.messages (announcements)               -> plugins/announcements.py (GitHub Releases)
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.path.join(ROOT, 'couchpotato')

REPLACEMENTS = {
    'movie.info': 'media/movie/providers/info/themoviedb.py',
    'movie.search': 'media/movie/providers/info/themoviedb.py',
    'info.search': 'media/movie/providers/info/themoviedb.py',
    'movie.is_movie': 'media/movie/providers/info/themoviedb.py',
    'movie.info.release_date': 'media/movie/providers/info/themoviedb.py',
    'movie.suggest': 'media/movie/providers/info/themoviedb.py',
    'release.validate': 'plugins/scenecheck.py',
    'cp.messages': 'plugins/announcements.py',
}


def pythonFiles():
    for folder, _, files in os.walk(CODE):
        for name in files:
            if name.endswith('.py'):
                path = os.path.join(folder, name)
                with open(path, encoding = 'utf-8') as f:
                    yield path, f.read()


class NoCouchPotatoApiTest(unittest.TestCase):

    def test_provider_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(CODE, 'core/media/movie/providers/info/couchpotatoapi.py')))

    def test_no_code_calls_the_api(self):
        hits = [p for p, text in pythonFiles() if '//api.couchpota.to' in text or "Env.setting('api_base_url')" in text]
        self.assertEqual(hits, [])

    def test_setting_is_gone(self):
        with open(os.path.join(CODE, 'core/_base/_core.py'), encoding = 'utf-8') as f:
            self.assertNotIn("'api_base_url'", f.read())

    def test_every_api_event_still_has_an_answer(self):
        for event, path in REPLACEMENTS.items():
            with open(os.path.join(CODE, 'core', path), encoding = 'utf-8') as f:
                text = f.read()
            self.assertTrue(re.search(r"addEvent\('%s'," % re.escape(event), text), '%s not registered in %s' % (event, path))


if __name__ == '__main__':
    unittest.main()
