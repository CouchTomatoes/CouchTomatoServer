"""
Tests for the opt-in subtitle sources (board #47): couchpotato/core/plugins/subtitle_providers.py and how
subtitle.py uses them. Fixtures are real replies for Oppenheimer (tt15398776), trimmed, 2026-11-28.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.plugins import subtitle
from couchpotato.core.plugins import subtitle_providers as providers
from couchpotato.core.plugins.subtitle import Subtitle

FIX = os.path.join(root, 'tests', 'fixtures')
SRT = b'1\r\n00:00:01,000 --> 00:00:02,000\r\nShalom\r\n'


def fixture(name):
    with open(os.path.join(FIX, name), 'rb') as f:
        return f.read()


def makeZip(data):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('Oppenheimer.srt', data)
    return buf.getvalue()


def plugin(settings):
    p = Subtitle.__new__(Subtitle)
    p.conf = lambda name, **kw: settings.get(name)
    return p


class SettingsTest(unittest.TestCase):

    def test_every_provider_has_a_switch_and_only_yts_is_on(self):
        opts = dict((o['name'], o) for o in providers.settingsOptions())
        for key in ('yts_subs', 'opensubtitles', 'wizdom', 'subswiki', 'thesubdb', 'subscenter',
                    'addic7ed', 'tvsubtitles', 'bierdopje', 'subtitulos'):
            self.assertIn(key, opts)
            self.assertEqual(opts[key]['type'], 'bool')
            self.assertEqual(opts[key]['default'], key == 'yts_subs', key)
        for key in ('addic7ed', 'tvsubtitles', 'bierdopje', 'subtitulos'):
            self.assertIn('*supported for TV shows', opts[key]['description'])
        for key in ('opensubtitles_username', 'opensubtitles_password', 'opensubtitles_api_key'):
            self.assertIn(key, opts)
        self.assertEqual(opts['opensubtitles_password']['type'], 'password')
        self.assertEqual(opts['opensubtitles_username']['label'], 'OpenSubtitles Username')
        self.assertEqual(opts['yts_subs']['label'], 'YTS subs')

    def test_settings_group_carries_the_switches(self):
        names = [o['name'] for o in subtitle.config[0]['groups'][0]['options']]
        self.assertIn('enabled', names)
        self.assertIn('wizdom', names)

    def test_nothing_saved_means_yts_only_like_before(self):
        self.assertEqual([p.key for p in plugin({}).enabledProviders()], ['yts_subs'])

    def test_tv_only_providers_never_search_movies(self):
        on = dict((p.key, True) for p in providers.PROVIDERS)
        keys = [p.key for p in plugin(on).enabledProviders()]
        self.assertNotIn('addic7ed', keys)
        self.assertEqual(keys[0], 'yts_subs')
        self.assertIn('wizdom', keys)

    def test_language_limits(self):
        on = {'wizdom': True, 'subscenter': True}
        self.assertEqual([p.key for p in plugin(on).enabledProviders('en')], ['yts_subs'])
        self.assertEqual([p.key for p in plugin(on).enabledProviders('he')], ['yts_subs', 'wizdom', 'subscenter'])

    def test_switched_off_yts(self):
        self.assertEqual(plugin({'yts_subs': False}).enabledProviders(), [])


class ParseTest(unittest.TestCase):

    def test_opensubtitles_rows(self):
        rows = providers.parseOpenSubtitles(fixture('opensubtitles_com_oppenheimer_2026.json'), 'en')
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['slug'].startswith('opensubtitles:') for r in rows))
        self.assertTrue(all(r['code'] == 'en' for r in rows))
        self.assertIn('SDH', rows[0]['releases'])
        self.assertEqual(providers.parseOpenSubtitles(fixture('opensubtitles_com_oppenheimer_2026.json'), 'fr'), [])

    def test_wizdom_rows(self):
        rows = providers.parseWizdom(fixture('wizdom_oppenheimer_2026.json'))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['slug'], 'wizdom:320550')
        self.assertEqual(rows[0]['code'], 'he')
        self.assertIn('FraMeSToR', rows[0]['releases'][0])

    def test_split_slug(self):
        self.assertEqual(providers.splitSlug('oppenheimer-english-yify-1')[0].key, 'yts_subs')
        self.assertEqual(providers.splitSlug('wizdom:320550')[0].key, 'wizdom')
        self.assertEqual(providers.splitSlug('wizdom:320550')[1], '320550')
        self.assertIsNone(providers.splitSlug('nope:1')[0])

    def test_extract_plain_srt_and_zip(self):
        self.assertEqual(providers.extractSrt(SRT), SRT)
        self.assertEqual(providers.extractSrt(makeZip(SRT)), SRT)
        self.assertIsNone(providers.extractSrt(b'<html>error</html>'))


class DownloadTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.movie = os.path.join(self.dir, 'Oppenheimer (2023).mkv')
        open(self.movie, 'wb').close()
        self.calls = []

    def urlopen(self, url, **kw):
        self.calls.append(url)
        if 'wizdom.xyz/api/releases' in url:
            return fixture('wizdom_oppenheimer_2026.json')
        if 'wizdom.xyz/api/files/sub/' in url:
            return makeZip(SRT)
        if url.endswith('/login'):
            return json.dumps({'token': 'T'}).encode()
        if url.endswith('/download'):
            return json.dumps({'link': 'https://dl.example/x.srt'}).encode()
        if url == 'https://dl.example/x.srt':
            return SRT
        if 'opensubtitles.com/api/v1/subtitles' in url:
            return fixture('opensubtitles_com_oppenheimer_2026.json')
        raise AssertionError('unexpected url ' + url)

    def make(self, settings):
        p = plugin(settings)
        p.urlopen = mock.Mock(side_effect = self.urlopen)
        p.getCache = mock.Mock(side_effect = Exception('HTTP 404'))  # yts-subs has no page
        return p

    def test_falls_through_to_wizdom_for_hebrew(self):
        p = self.make({'wizdom': True})
        path = p.download('tt15398776', 'he', self.movie, 'Oppenheimer.2023.1080p.BluRay-FraMeSToR')
        self.assertEqual(path, os.path.join(self.dir, 'Oppenheimer (2023).he.srt'))
        with open(path, 'rb') as f:
            self.assertEqual(f.read(), SRT)
        self.assertEqual(p.last_source, 'Wizdom')
        self.assertTrue(any('/api/files/sub/320308' in c for c in self.calls))  # the 1080p BluRay row, not the 2160p one

    def test_wizdom_off_means_no_request(self):
        p = self.make({})
        self.assertIsNone(p.download('tt15398776', 'he', self.movie, 'x'))
        self.assertEqual(self.calls, [])

    def test_opensubtitles_needs_its_account(self):
        p = self.make({'opensubtitles': True})
        self.assertIsNone(p.download('tt15398776', 'en', self.movie, 'x'))
        self.assertEqual(self.calls, [])

    def test_opensubtitles_with_account_logs_in_and_downloads(self):
        providers.BY_KEY['opensubtitles'].token = None
        p = self.make({'opensubtitles': True, 'opensubtitles_username': 'u', 'opensubtitles_password': 'pw',
                       'opensubtitles_api_key': 'k'})
        path = p.download('tt15398776', 'en', self.movie, 'Oppenheimer.2023.1080p.BluRay.x265-YAWNTiC')
        self.assertTrue(path and os.path.isfile(path))
        self.assertTrue(any('imdb_id=15398776' in c for c in self.calls))
        self.assertEqual(p.urlopen.call_args_list[-2][1]['headers']['Authorization'], 'Bearer T')
        providers.BY_KEY['opensubtitles'].token = None

    def test_offline_provider_finds_nothing_quietly(self):
        p = self.make({'thesubdb': True, 'subswiki': True})
        self.assertIsNone(p.download('tt15398776', 'en', self.movie, 'x'))

    def test_chosen_wizdom_slug_is_fetched_directly(self):
        p = self.make({})
        path = p.download('tt15398776', 'he', self.movie, 'x', slug = 'wizdom:320308', replace = True)
        self.assertTrue(path)
        self.assertEqual(self.calls, ['https://wizdom.xyz/api/files/sub/320308'])


class ChooseInputTest(unittest.TestCase):

    def test_choose_rejects_unknown_provider_and_paths(self):
        p = plugin({})
        for slug in ('nope:1', '../etc', 'wizdom:1/2', ''):
            self.assertFalse(p.chooseView(id = 'x', language = 'he', slug = slug)['success'], slug)


if __name__ == '__main__':
    unittest.main()
