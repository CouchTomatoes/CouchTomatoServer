"""
Tests for the CouchTomato data folder / log names (step 3 of #29): new installs get the CouchTomato
folder, an install with data in the old CouchPotato folder keeps using it, and old log files are
renamed once so the Logs page keeps its history.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.helpers import variable
from couchpotato.core.helpers.variable import getDataDir, renameOldLogs


def touch(path, text = ''):
    os.makedirs(os.path.dirname(path), exist_ok = True)
    with open(path, 'w') as f:
        f.write(text)


def read(path):
    with open(path) as f:
        return f.read()


class DataDirTest(unittest.TestCase):

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        # Pretend to be Linux with this temp folder as home.
        for p in (mock.patch.object(variable.os, 'name', 'posix'),
                  mock.patch.object(variable.sys, 'platform', 'linux'),
                  mock.patch.object(variable, 'getUserDir', return_value = self.home)):
            p.start()
            self.addCleanup(p.stop)

    def test_new_install_gets_couchtomato_folder(self):
        self.assertEqual(getDataDir(), os.path.join(self.home, '.couchtomato'))

    def test_existing_couchpotato_folder_is_kept(self):
        os.mkdir(os.path.join(self.home, '.couchpotato'))
        self.assertEqual(getDataDir(), os.path.join(self.home, '.couchpotato'))

    def test_couchtomato_folder_wins_when_both_exist(self):
        os.mkdir(os.path.join(self.home, '.couchpotato'))
        os.mkdir(os.path.join(self.home, '.couchtomato'))
        self.assertEqual(getDataDir(), os.path.join(self.home, '.couchtomato'))

    def test_macos_names(self):
        support = os.path.join(self.home, 'Library', 'Application Support')
        with mock.patch.object(variable.sys, 'platform', 'darwin'):
            self.assertEqual(getDataDir(), os.path.join(support, 'CouchTomato'))
            os.makedirs(os.path.join(support, 'CouchPotato'))
            self.assertEqual(getDataDir(), os.path.join(support, 'CouchPotato'))

    def test_macos_keeps_data_written_to_the_linux_folder(self):
        # Python 3 macOS installs so far used ~/.couchpotato (the platform check never matched).
        os.mkdir(os.path.join(self.home, '.couchpotato'))
        with mock.patch.object(variable.sys, 'platform', 'darwin'):
            self.assertEqual(getDataDir(), os.path.join(self.home, '.couchpotato'))


class RenameOldLogsTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def test_fresh_folder(self):
        self.assertEqual(renameOldLogs(self.dir), os.path.join(self.dir, 'CouchTomato.log'))
        self.assertEqual(os.listdir(self.dir), [])

    def test_old_logs_are_renamed_with_their_contents(self):
        touch(os.path.join(self.dir, 'CouchPotato.log'), 'now')
        touch(os.path.join(self.dir, 'CouchPotato.log.1'), 'older')
        touch(os.path.join(self.dir, 'other.txt'), 'x')
        path = renameOldLogs(self.dir)
        self.assertEqual(path, os.path.join(self.dir, 'CouchTomato.log'))
        self.assertEqual(sorted(os.listdir(self.dir)), ['CouchTomato.log', 'CouchTomato.log.1', 'other.txt'])
        self.assertEqual(read(os.path.join(self.dir, 'CouchTomato.log.1')), 'older')

    def test_never_overwrites_a_new_log(self):
        touch(os.path.join(self.dir, 'CouchPotato.log'), 'old')
        touch(os.path.join(self.dir, 'CouchTomato.log'), 'new')
        renameOldLogs(self.dir)
        self.assertEqual(read(os.path.join(self.dir, 'CouchTomato.log')), 'new')
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'CouchPotato.log')))


if __name__ == '__main__':
    unittest.main()
