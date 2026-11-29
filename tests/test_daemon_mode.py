"""
Tests for daemon mode (--daemon --pid_file, libs/daemon.py), card #145.

On Python 3 the forked child died on the Py2 builtin file() before writing the pid file, so
--daemon printed nothing, exited 0 and left no app running. After that, on macOS the child
could not listen: the event loop made before the fork has a kqueue that fork() does not keep.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from daemon import Daemon


@unittest.skipIf(os.name == 'nt', 'no fork() on Windows')
class DaemonizeTest(unittest.TestCase):

    def run_daemonized(self, body):
        # A real double fork in a separate interpreter: the child writes a marker file.
        tmp = tempfile.mkdtemp()
        pid_file = os.path.join(tmp, 'app.pid')
        marker = os.path.join(tmp, 'marker')
        out = os.path.join(tmp, 'out.log')
        script = textwrap.dedent('''
            import os, sys, time
            sys.path.insert(0, %(root)r)
            sys.path.insert(0, os.path.join(%(root)r, 'libs'))
            from daemon import Daemon
            d = Daemon(%(pid)r, stdout = %(out)r, stderr = %(out)r)
            d.daemonize()
            %(body)s
        ''') % {'root': root, 'pid': pid_file, 'out': out, 'body': body.replace('MARKER', repr(marker))}
        parent = subprocess.run([sys.executable, '-c', script], timeout = 30)
        for _ in range(100):
            if os.path.exists(marker):
                break
            time.sleep(0.05)
        return parent, pid_file, marker, out

    def test_child_survives_writes_pid_file_and_cleans_up(self):
        parent, pid_file, marker, out = self.run_daemonized(textwrap.dedent('''
            with open(MARKER + '.tmp', 'w') as f:
                f.write('%d %d %s' % (os.getpid(), os.getppid(), open(d.pidfile).read().strip()))
            os.rename(MARKER + '.tmp', MARKER)
            print('to the log')
            time.sleep(0.5)
        '''))
        self.assertEqual(parent.returncode, 0)
        self.assertTrue(os.path.exists(marker), 'the daemonized child never ran (file() crash?)')
        child_pid, child_ppid, pid_in_file = open(marker).read().split()
        self.assertEqual(child_pid, pid_in_file)
        self.assertNotEqual(int(child_ppid), os.getpid())  # detached from us
        # atexit removes the pid file when the daemon ends; stdout went to the log
        for _ in range(100):
            if not os.path.exists(pid_file):
                break
            time.sleep(0.05)
        self.assertFalse(os.path.exists(pid_file))
        self.assertIn('to the log', open(out).read())


class PidFileTest(unittest.TestCase):

    def setUp(self):
        self.pid_file = os.path.join(tempfile.mkdtemp(), 'app.pid')
        self.d = Daemon(self.pid_file)

    def test_read_missing_or_garbage_is_none(self):
        self.assertIsNone(self.d.readpid())
        with open(self.pid_file, 'w') as f:
            f.write('not a pid')
        self.assertIsNone(self.d.readpid())

    def test_write_then_read(self):
        self.d.writepid()
        self.assertEqual(self.d.readpid(), os.getpid())

    @unittest.skipIf(os.name == 'nt', 'POSIX signals')
    def test_stop_of_a_dead_pid_removes_the_stale_file(self):
        p = subprocess.Popen([sys.executable, '-c', 'pass'])
        p.wait()
        with open(self.pid_file, 'w') as f:
            f.write('%d\n' % p.pid)
        self.d.stop()
        self.assertFalse(os.path.exists(self.pid_file))

    @unittest.skipIf(os.name == 'nt', 'POSIX signals')
    def test_stop_kills_a_running_pid(self):
        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
        with open(self.pid_file, 'w') as f:
            f.write('%d\n' % p.pid)
        import threading
        threading.Thread(target = p.wait, daemon = True).start()  # reap it so kill() sees it gone
        self.d.stop()
        self.assertIsNotNone(p.poll())
        self.assertFalse(os.path.exists(self.pid_file))


class RenewLoopTest(unittest.TestCase):

    def test_renew_gives_a_new_main_loop(self):
        import importlib
        api = importlib.import_module("couchpotato.api")  # the package re-exports a dict named api
        old = api.main_ioloop
        new = api.renewMainIOLoop()
        self.assertIsNot(new, old)
        self.assertIs(api.main_ioloop, new)


if __name__ == '__main__':
    unittest.main()
