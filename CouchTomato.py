#!/usr/bin/env python3
from __future__ import print_function
from logging import handlers
from os.path import dirname
import logging
import os
import select
import signal
import socket
import subprocess
import sys
import traceback

# The database (codernitydb3's hash index) places keys with Python's hash(), which
# Python 3 randomises per process unless PYTHONHASHSEED is fixed - so a database
# written in one run can't be read in the next. Existing databases were written
# with seed 0, so re-launch with it when started any other way. Frozen builds
# can't re-exec this script; packaging/couchtomato.spec bakes hash_seed=0 in.
if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0' and not getattr(sys, 'frozen', False):
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + sys.argv[1:])

# Root path
base_path = dirname(os.path.abspath(__file__))

# Roll back an automatic update that can't start. Runs before anything from the app is
# imported, because a broken update may be exactly what fails to import.
if __name__ == '__main__':
    import update_guard
    update_guard.on_start(base_path, [os.path.abspath(__file__)] + sys.argv[1:])

# Insert local directories into path
sys.path.insert(0, os.path.join(base_path, 'libs'))

from couchpotato.environment import Env
from couchpotato.core.helpers.variable import getDataDir, removePyc


# Remove pyc files before dynamic load (sees .pyc files regular .py modules)
removePyc(base_path)


def restartCommand(frozen, executable, script, argv):
    # A frozen build (PyInstaller) is its own program: passing the script path as well
    # made argparse reject it ("unrecognized arguments"), so the app never came back.
    if frozen:
        return [executable] + list(argv)
    return [executable, script] + list(argv)


def relaunch(args, os_name = os.name, execv = os.execv, popen = subprocess.Popen):
    # POSIX: replace this process in place, keeping its PID. Spawning a child and exiting
    # (the old way) ends the main process, so systemd killed the child with the service's
    # cgroup and only came back through Restart= (and not at all with Restart=on-failure),
    # and in Docker - where this is PID 1 - the container stopped unless it had a
    # restart policy. Windows has no real exec, so it keeps spawning a new process.
    if os_name == 'nt':
        popen(args)
        return
    if getattr(sys, 'frozen', False):
        # PyInstaller >= 6.9: start the bootloader as a new, independent instance
        os.environ['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    execv(args[0], args)


class Loader(object):

    do_restart = False

    def __init__(self):

        # Get options via arg
        from couchpotato.runner import getOptions
        self.options = getOptions(sys.argv[1:])

        # Load settings
        settings = Env.get('settings')
        settings.setFile(self.options.config_file)

        # Create data dir if needed
        if self.options.data_dir:
            self.data_dir = self.options.data_dir
        else:
            self.data_dir = os.path.expanduser(Env.setting('data_dir'))

        if self.data_dir == '':
            self.data_dir = getDataDir()

        if not os.path.isdir(self.data_dir):
            os.makedirs(self.data_dir)

        # Create logging dir
        self.log_dir = os.path.join(self.data_dir, 'logs')
        if not os.path.isdir(self.log_dir):
            os.makedirs(self.log_dir)

        # Logging
        from couchpotato.core.logger import CPLog
        self.log = CPLog(__name__)

        formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s', '%H:%M:%S')
        hdlr = handlers.RotatingFileHandler(os.path.join(self.log_dir, 'error.log'), 'a', 500000, 10)
        hdlr.setLevel(logging.CRITICAL)
        hdlr.setFormatter(formatter)
        self.log.logger.addHandler(hdlr)

    def addSignals(self):
        signal.signal(signal.SIGINT, self.onExit)
        signal.signal(signal.SIGTERM, lambda signum, stack_frame: sys.exit(1))

        from couchpotato.core.event import addEvent
        addEvent('app.do_shutdown', self.setRestart)

    def setRestart(self, restart):
        self.do_restart = restart
        return True

    def onExit(self, signal, frame):
        from couchpotato.core.event import fireEvent
        fireEvent('app.shutdown', single=True)

    def run(self):

        self.addSignals()

        from couchpotato.runner import runCouchPotato
        runCouchPotato(self.options, base_path, sys.argv[1:], data_dir = self.data_dir, log_dir = self.log_dir, Env = Env)

        if self.do_restart:
            self.restart()

    def restart(self):
        try:
            # remove old pidfile first. Not daemon.stop(): that sends SIGTERM to the pid in
            # the file, which is this very process.
            try:
                if self.runAsDaemon():
                    try:
                        self.daemon.delpid()
                    except:
                        pass
            except:
                self.log.critical(traceback.format_exc())

            # Release log files and shutdown logger
            logging.shutdown()

            relaunch(restartCommand(getattr(sys, 'frozen', False), sys.executable,
                                    os.path.join(base_path, os.path.basename(__file__)), sys.argv[1:]))
        except:
            self.log.critical(traceback.format_exc())

    def daemonize(self):

        if self.runAsDaemon():
            try:
                from daemon import Daemon
                self.daemon = Daemon(self.options.pid_file)
                self.daemon.daemonize()
                from couchpotato.api import renewMainIOLoop
                renewMainIOLoop()
            except SystemExit:
                raise
            except:
                self.log.critical(traceback.format_exc())

    def runAsDaemon(self):
        return self.options.daemon and self.options.pid_file


if __name__ == '__main__':
    l = None
    try:
        l = Loader()
        l.daemonize()
        l.run()
    except KeyboardInterrupt:
        pass
    except select.error:
        pass
    except SystemExit:
        raise
    except socket.error as e:
        # log when socket receives SIGINT, but continue.
        # previous code would have skipped over other types of IO errors too.
        if e.errno != 4:
            try:
                l.log.critical(traceback.format_exc())
            except:
                print(traceback.format_exc())
            raise
    except:
        try:
            # if this fails we will have two tracebacks
            # one for failing to log, and one for the exception that got us here.
            if l:
                l.log.critical(traceback.format_exc())
            else:
                print(traceback.format_exc())
        except:
            print(traceback.format_exc())
        raise
