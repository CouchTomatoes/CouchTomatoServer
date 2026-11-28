"""
Tests for the in-app Restart (CouchTomato.py restartCommand / relaunch).

On POSIX the app must replace itself in place (same PID): spawning a child and exiting let
systemd kill the child with the service and stopped a Docker container (the app is PID 1).
A frozen build must not be handed the script path, or argparse rejects it and nothing starts.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import importlib.util
import os
import sys
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

spec = importlib.util.spec_from_file_location('couchpotato_main', os.path.join(root, 'CouchTomato.py'))
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)


class RestartCommandTest(unittest.TestCase):

    def test_source_install_runs_the_script_with_the_same_arguments(self):
        self.assertEqual(
            main.restartCommand(False, '/venv/bin/python', '/app/CouchTomato.py', ['--data_dir', '/d']),
            ['/venv/bin/python', '/app/CouchTomato.py', '--data_dir', '/d'])

    def test_frozen_build_gets_no_script_path(self):
        self.assertEqual(
            main.restartCommand(True, '/Applications/CouchTomato.app/Contents/MacOS/CouchTomato', '/x/CouchTomato.py', ['--quiet']),
            ['/Applications/CouchTomato.app/Contents/MacOS/CouchTomato', '--quiet'])

    def test_frozen_arguments_parse(self):
        # The old command put the script path first; argparse must accept what we send now
        from couchpotato.runner import getOptions
        args = main.restartCommand(True, '/bin/CouchTomato', '/x/CouchTomato.py', ['--data_dir', '/d'])
        self.assertEqual(getOptions(args[1:]).data_dir, '/d')
        with self.assertRaises(SystemExit):
            getOptions(['/x/CouchTomato.py', '--data_dir', '/d'])


class RelaunchTest(unittest.TestCase):

    def setUp(self):
        self.calls = []

    def execv(self, path, args):
        self.calls.append(('execv', path, args))

    def popen(self, args):
        self.calls.append(('popen', args))

    def test_posix_replaces_the_process_in_place(self):
        main.relaunch(['/py', '/app/CouchTomato.py'], os_name = 'posix', execv = self.execv, popen = self.popen)
        self.assertEqual(self.calls, [('execv', '/py', ['/py', '/app/CouchTomato.py'])])

    def test_windows_spawns_a_new_process(self):
        main.relaunch(['C:\\py.exe', 'CouchTomato.py'], os_name = 'nt', execv = self.execv, popen = self.popen)
        self.assertEqual(self.calls, [('popen', ['C:\\py.exe', 'CouchTomato.py'])])


if __name__ == '__main__':
    unittest.main()
