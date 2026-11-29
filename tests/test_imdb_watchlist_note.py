"""
IMDb watchlist import (board #34). IMDb answers watchlist pages with a bot challenge, so the import finds nothing.
Decided 2026-11-25: keep the setting, say so in its description and point to Trakt / Letterboxd; the run logs the
same pointer when an enabled watchlist returns no movies.
Run from the repo root:  PYTHONHASHSEED=0 python3 -m unittest discover -s tests
"""
import os
import sys
import unittest
from unittest import mock

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.media.movie.providers.automation import imdb


def watchlistGroup():
    for group in imdb.config[0]['groups']:
        if group['name'] == 'imdb_automation_watchlist':
            return group


def watchlist(urls, enabled):
    provider = imdb.IMDBWatchlist.__new__(imdb.IMDBWatchlist)
    settings = {'automation_urls': urls, 'automation_urls_use': enabled}
    provider.conf = lambda key, **kw: settings[key]
    provider.shuttingDown = lambda: False
    return provider


class SettingNote(unittest.TestCase):

    def test_setting_is_kept(self):
        self.assertIsNotNone(watchlistGroup())

    def test_description_points_to_trakt_and_letterboxd(self):
        text = watchlistGroup()['description']
        self.assertIn('IMDb blocks', text)
        self.assertIn('Trakt', text)
        self.assertIn('Letterboxd', text)


class RunLogsThePointer(unittest.TestCase):

    URL = 'https://www.imdb.com/user/ur12345678/watchlist'

    def test_blocked_page_logs_the_pointer(self):
        provider = watchlist(self.URL, '1')
        with mock.patch.object(imdb.IMDBWatchlist, 'getFromURL', return_value = []), \
                mock.patch.object(imdb, 'log') as log:
            self.assertEqual(provider.getIMDBids(), [])
        log.warning.assert_called_once_with(imdb.BLOCKED_NOTE)
        self.assertIn('Letterboxd', imdb.BLOCKED_NOTE)

    def test_working_page_logs_nothing(self):
        provider = watchlist(self.URL, '1')
        with mock.patch.object(imdb.IMDBWatchlist, 'getFromURL', return_value = ['tt0133093']), \
                mock.patch.object(imdb, 'log') as log:
            self.assertEqual(provider.getIMDBids(), ['tt0133093'])
        log.warning.assert_not_called()

    def test_disabled_list_logs_nothing(self):
        provider = watchlist(self.URL, '0')
        with mock.patch.object(imdb.IMDBWatchlist, 'getFromURL', return_value = []) as fetch, \
                mock.patch.object(imdb, 'log') as log:
            self.assertEqual(provider.getIMDBids(), [])
        fetch.assert_not_called()
        log.warning.assert_not_called()


if __name__ == '__main__':
    unittest.main()
