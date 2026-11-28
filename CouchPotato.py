#!/usr/bin/env python3
# Kept so existing installs keep starting: systemd units, init scripts, Docker
# commands and shortcuts made for CouchPotato all run this file. The real entry
# script is CouchTomato.py; this runs it in the same process (same PID, same
# arguments). Restarts and the PYTHONHASHSEED re-exec go to CouchTomato.py.
import os
import runpy

if __name__ == '__main__':
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'CouchTomato.py'), run_name = '__main__')
