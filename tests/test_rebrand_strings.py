"""Text a user reads says CouchTomato, not CouchPotato (board #29, step 1).

"CouchPotato" may still appear where it is meant: "the old CouchPotato look", the old
Trakt app, upstream links, class/module names. This test only pins the strings that
were renamed so they don't slip back, and checks no notification still pulls its icon
from the dead upstream repo.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding = 'utf-8') as f:
        return f.read()


class RebrandStringsTest(unittest.TestCase):

    RENAMED = {
        'couchpotato/static/scripts/couchpotato.js': [
            'About CouchTomato', 'want to restart CouchTomato?', 'want to shut down CouchTomato?', '+CouchTomato'],
        'couchpotato/static/scripts/page/about.js': ['About This CouchTomato', 'Help Support CouchTomato'],
        'couchpotato/core/plugins/wizard/static/wizard.js': ['Welcome to CouchTomato'],
        'couchpotato/core/plugins/userscript/static/userscript.js': ['+CouchTomato'],
        'couchpotato/core/_base/updater/static/updater.js': ['while CouchTomato is being updated'],
        'couchpotato/core/notifications/base.py': ["default_title = 'CouchTomato'"],
        'couchpotato/core/plugins/userscript/template.js_tmpl': ['@name        CouchTomato UserScript'],
        'couchpotato/runner.py': ['needed for CouchTomato is', 'as CouchTomato needs some space'],
    }

    # "CP" was the old app's short name; text a user reads must not use it any more
    # (X-CP-* headers and the scanner's ".cp(tt…)" tag are wire/file formats, kept).
    NO_CP = [
        'couchpotato/core/plugins/wizard/static/wizard.js',
        'couchpotato/core/downloaders/nzbget.py',
        'couchpotato/core/downloaders/sabnzbd.py',
        'couchpotato/core/downloaders/nzbvortex.py',
        'couchpotato/core/downloaders/putio/__init__.py',
        'couchpotato/core/plugins/renamer.py',
        'couchpotato/core/media/movie/searcher.py',
        'couchpotato/core/media/movie/_base/static/movie.actions.js',
    ]

    def test_no_cp_short_name_in_text(self):
        pat = re.compile(r'[\x27"][^\x27"\n]*\bCP\b[^\x27"\n]*[\x27"]')
        for rel in self.NO_CP:
            hits = [m.group(0) for m in pat.finditer(read(rel)) if 'X-CP-' not in m.group(0)]
            self.assertEqual([], hits, rel)

    def test_renamed_strings_present(self):
        for rel, needles in self.RENAMED.items():
            text = read(rel)
            for needle in needles:
                self.assertIn(needle, text, '%s lost %r' % (rel, needle))

    def test_bundle_rebuilt(self):
        # combined.*.min.js is what the browser loads; it must carry the source change
        base = read('couchpotato/static/scripts/combined.base.min.js')
        plugins = read('couchpotato/static/scripts/combined.plugins.min.js')
        self.assertIn('About CouchTomato', base)
        self.assertNotIn('About CouchPotato', base)
        self.assertIn('Welcome to CouchTomato', plugins)
        self.assertIn('what more CouchTomato can do', plugins)

    def test_no_icons_from_upstream_repo(self):
        pat = re.compile(r'raw\.github(usercontent)?\.com/CouchPotato/')
        hits = []
        for dirpath, _, files in os.walk(os.path.join(ROOT, 'couchpotato', 'core', 'notifications')):
            for name in files:
                if name.endswith('.py') and pat.search(read(os.path.join(dirpath, name))):
                    hits.append(name)
        self.assertEqual([], hits)

    def test_icon_urls_point_at_files_that_exist(self):
        pat = re.compile(r'CouchTomatoes/CouchTomatoServer/main/(couchpotato/static/images/[\w./%-]+?\.png)')
        found = 0
        for dirpath, _, files in os.walk(os.path.join(ROOT, 'couchpotato', 'core', 'notifications')):
            for name in files:
                if not name.endswith('.py'):
                    continue
                for m in pat.finditer(read(os.path.join(dirpath, name))):
                    found += 1
                    rel = m.group(1).replace('%s', 'small')
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)
        self.assertGreater(found, 3)


if __name__ == '__main__':
    unittest.main()


class UserAgentTest(unittest.TestCase):
    """Indexers, SABnzbd and OMDb see the app by its User-Agent (step 2 of #29)."""

    def test_identifier_says_couchtomato(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'libs'))
        from couchpotato.environment import Env
        self.assertEqual('CouchTomato', Env._appname)
        self.assertTrue(Env.getIdentifier().startswith('CouchTomato '), Env.getIdentifier())
