"""
CouchPotato.py is kept as a shim for installs whose service/init/Docker command still
names it (#29 step 4). It must start the real app (CouchTomato.py), not just exit.
"""
import os
import subprocess
import sys
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class EntryShimTest(unittest.TestCase):

    def run_help(self, script):
        env = dict(os.environ, PYTHONHASHSEED = '0')
        return subprocess.run([sys.executable, os.path.join(root, script), '--help'], cwd = root, env = env,
                              stdout = subprocess.PIPE, stderr = subprocess.STDOUT, timeout = 60, universal_newlines = True)

    def test_new_entry_script(self):
        out = self.run_help('CouchTomato.py')
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn('usage: CouchTomato.py', out.stdout)
        self.assertIn('--data_dir', out.stdout)

    def test_old_name_runs_the_real_app(self):
        out = self.run_help('CouchPotato.py')
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn('usage: CouchTomato.py', out.stdout)
        self.assertIn('--data_dir', out.stdout)


if __name__ == '__main__':
    unittest.main()
