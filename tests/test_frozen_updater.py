"""
Tests for the updater inside the built apps (macOS .dmg, Linux AppImage, Windows installer/zip) — card #148.

A PyInstaller build has no .git and no version file, so it showed version 'unknown' and used the
source updater, which would rewrite files inside the bundle. FrozenUpdater reads the version baked
in by packaging/couchtomato.spec (build-version.json), checks GitHub Releases, never replaces itself
and says where to download the new version.

Run from the repo root:  python3 -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core._base.updater import main as updater

RELEASE = json.dumps({'tag_name': 'v4.0.90', 'published_at': '2026-12-01T10:00:00Z',
                      'html_url': 'https://github.com/CouchTomatoes/CouchTomatoServer/releases/tag/v4.0.90'}).encode()


class FrozenUpdaterTest(unittest.TestCase):

    def make(self, data):
        u = updater.FrozenUpdater()
        if data is None:
            u.baked_file = os.path.join(tempfile.mkdtemp(), 'missing.json')
        else:
            f = tempfile.NamedTemporaryFile('w', suffix = '.json', delete = False)
            json.dump(data, f)
            f.close()
            self.addCleanup(os.remove, f.name)
            u.baked_file = f.name
        return u

    def test_baked_file_sits_next_to_version_py(self):
        # the spec puts version.py and build-version.json both at the bundle root ('.')
        self.assertEqual(updater.FrozenUpdater().baked_file, os.path.join(root, 'build-version.json'))

    def test_version_is_the_release_not_unknown(self):
        v = self.make({'version': 'v4.0.83', 'hash': 'abcdef1234567890', 'date': 1795562184}).getVersion()
        self.assertEqual(v['type'], 'app')
        self.assertEqual(v['hash'], 'abcdef1234567890')
        self.assertTrue(v['repr'].startswith('app:(CouchTomatoes:CouchTomatoServer) v4.0.83 abcdef12'), v['repr'])

    def test_missing_file_still_says_what_it_is(self):
        v = self.make(None).getVersion()
        self.assertEqual(v['type'], 'app')
        self.assertIn('dev build', v['repr'])

    def test_finds_a_newer_release_and_says_where(self):
        u = self.make({'version': 'v4.0.83', 'hash': 'a', 'date': 1})
        with mock.patch.object(u, 'getCache', return_value = RELEASE):
            self.assertTrue(u.check())
        self.assertEqual(u.update_version['version'], 'v4.0.90')
        self.assertIn('releases/tag/v4.0.90', u.update_version['url'])
        self.assertIn('download v4.0.90', u.how_to_update)
        info = u.info()
        self.assertFalse(info['can_update'])

    def test_same_or_older_release_is_not_an_update(self):
        for current in ('v4.0.90', 'v4.0.100'):
            u = self.make({'version': current, 'hash': 'a', 'date': 1})
            with mock.patch.object(u, 'getCache', return_value = RELEASE):
                self.assertFalse(u.check(), current)

    def test_dev_build_is_never_told_to_update(self):
        u = self.make({'version': None, 'hash': 'a', 'date': 1})
        with mock.patch.object(u, 'getCache', return_value = RELEASE):
            self.assertFalse(u.check())

    def test_never_replaces_itself(self):
        u = self.make({'version': 'v4.0.83', 'hash': 'a', 'date': 1})
        self.assertFalse(u.can_update)
        self.assertFalse(u.doUpdate())

    def test_version_numbers_compare_as_numbers(self):
        self.assertGreater(updater.versionTuple('v4.0.100'), updater.versionTuple('v4.0.99'))
        self.assertIsNone(updater.versionTuple('unknown'))


if __name__ == '__main__':
    unittest.main()
