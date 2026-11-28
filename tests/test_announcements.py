"""Announcements come from the GitHub Releases feed (a real HTTP fetch of a fake feed), not api.couchpota.to."""
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from couchpotato.core.plugins import announcements
from couchpotato.core.plugins.announcements import Announcements, toMessages, publishedTime

T1 = '2026-11-28T17:56:57Z'
T2 = '2026-11-28T18:06:47Z'
T3 = '2026-11-28T22:56:01Z'


def release(tag, published, **extra):
    r = {'tag_name': tag, 'name': tag, 'published_at': published, 'draft': False, 'prerelease': False,
         'html_url': 'https://github.com/CouchTomatoes/CouchTomatoServer/releases/tag/%s' % tag}
    r.update(extra)
    return r


FEED = [release('v4.0.81', T3), release('v4.0.80', T2), release('v4.0.79', T1),
        release('v4.0.82-rc', T3, prerelease = True), release('v4.0.83', T3, draft = True)]


class FakeGitHub(object):
    """Serves `body` on any GET and records the paths asked for."""

    def __init__(self, body, status = 200):
        self.paths = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                outer.paths.append(self.path)
                payload = body.encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        self.httpd = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:%s/repos/CouchTomatoes/CouchTomatoServer/releases?per_page=10' % self.httpd.server_port
        threading.Thread(target = self.httpd.serve_forever, daemon = True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def makePlugin(url):
    p = Announcements.__new__(Announcements)
    p.releases_url = url
    # urlopen's host bookkeeping is not what is tested here; a plain fetch of the URL is
    import urllib.request

    def urlopen(u, timeout = 30, show_error = True, headers = None, **kw):
        with urllib.request.urlopen(urllib.request.Request(u, headers = headers or {}), timeout = 5) as r:
            return r.read()
    p.urlopen = urlopen
    return p


class AnnouncementsTest(unittest.TestCase):

    def fetch(self, body, last_check = 0, status = 200):
        gh = FakeGitHub(body, status)
        self.addCleanup(gh.close)
        return makePlugin(gh.url).getMessages(last_check = last_check), gh.paths

    def test_feed_is_github_not_couchpota_to(self):
        self.assertTrue(announcements.RELEASES_URL.startswith('https://api.github.com/repos/CouchTomatoes/CouchTomatoServer/releases'))
        self.assertNotIn('couchpota.to', announcements.RELEASES_URL)

    def test_first_check_shows_only_the_newest(self):
        messages, paths = self.fetch(json.dumps(FEED))
        self.assertEqual(len(paths), 1)  # a real request reached the fake feed
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]['time'], publishedTime(T3))
        self.assertEqual(messages[0]['message'],
                         'CouchTomato v4.0.81 released: https://github.com/CouchTomatoes/CouchTomatoServer/releases/tag/v4.0.81')

    def test_later_check_shows_only_newer_ones(self):
        messages, _ = self.fetch(json.dumps(FEED), last_check = publishedTime(T1))
        self.assertEqual([m['message'].split()[1] for m in messages], ['v4.0.81', 'v4.0.80'])

    def test_nothing_new(self):
        messages, _ = self.fetch(json.dumps(FEED), last_check = publishedTime(T3))
        self.assertEqual(messages, [])

    def test_drafts_and_prereleases_never_shown(self):
        messages = toMessages(FEED, last_check = 1)
        self.assertFalse([m for m in messages if 'rc' in m['message'] or 'v4.0.83' in m['message']])

    def test_long_offline_is_capped(self):
        feed = [release('v4.1.%s' % i, '2026-12-%02dT00:00:00Z' % (i + 1)) for i in range(8)]
        messages = toMessages(feed, last_check = 1)
        self.assertEqual(len(messages), announcements.MAX_NEW)
        self.assertEqual(messages[0]['message'].split()[1], 'v4.1.7')

    def test_bad_answers_give_nothing(self):
        self.assertEqual(self.fetch('<html>for sale</html>')[0], [])
        self.assertEqual(self.fetch(json.dumps({'message': 'API rate limit exceeded'}))[0], [])
        self.assertEqual(self.fetch('', status = 500)[0], [])

    def test_shape_checkmessages_expects(self):
        for m in toMessages(FEED):
            self.assertEqual(set(m), {'time', 'message', 'important'})
            self.assertIsInstance(m['time'], int)
            self.assertIsInstance(m['message'], str)


if __name__ == '__main__':
    unittest.main()
