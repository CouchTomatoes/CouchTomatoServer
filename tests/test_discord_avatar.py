"""Discord posts a real webhook request whose avatar never points at the parked couchpota.to domain."""
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from couchpotato.core.notifications import discord
from couchpotato.core.notifications.discord import Discord, DEFAULT_AVATAR


class FakeWebhook(object):
    """A local HTTP server that keeps every JSON body posted to it and answers with `status`."""

    def __init__(self, status = 204):
        self.bodies = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get('Content-Length') or 0)
                outer.bodies.append(json.loads(self.rfile.read(length).decode('utf-8')))
                self.send_response(status)
                self.end_headers()

            def log_message(self, *args):
                pass

        self.httpd = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:%s/api/webhooks/1/x' % self.httpd.server_port
        threading.Thread(target = self.httpd.serve_forever, daemon = True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def makeDiscord(conf):
    d = Discord.__new__(Discord)
    d.conf = lambda key, *a, **kw: conf.get(key)
    return d


class DiscordAvatarTest(unittest.TestCase):

    def send(self, avatar_url, status = 204):
        hook = FakeWebhook(status)
        self.addCleanup(hook.close)
        d = makeDiscord({'webhook_url': hook.url, 'bot_name': 'CouchTomato', 'avatar_url': avatar_url,
                         'discord_tts': 0, 'include_imdb': False})
        ok = d.notify('Snatched Big Buck Bunny')
        return ok, hook.bodies

    def test_default_is_not_couchpota_to(self):
        option = [o for g in discord.config[0]['groups'] for o in g['options'] if o['name'] == 'avatar_url'][0]
        self.assertEqual(option['default'], DEFAULT_AVATAR)
        self.assertNotIn('couchpota.to', DEFAULT_AVATAR)

    def test_saved_old_default_is_replaced(self):
        # Existing installs have the old default written in settings.conf.
        ok, bodies = self.send('https://couchpota.to/media/images/couch.png')
        self.assertTrue(ok)
        self.assertEqual(len(bodies), 1)
        self.assertEqual(bodies[0]['avatar_url'], DEFAULT_AVATAR)
        self.assertEqual(bodies[0]['content'], 'Snatched Big Buck Bunny')
        self.assertIs(bodies[0]['tts'], False)

    def test_own_avatar_is_kept(self):
        ok, bodies = self.send('https://example.com/me.png')
        self.assertTrue(ok)
        self.assertEqual(bodies[0]['avatar_url'], 'https://example.com/me.png')

    def test_refused_webhook_returns_false(self):
        # The old code read r.status_code inside except, so a failure raised NameError instead.
        ok, bodies = self.send('', status = 404)
        self.assertFalse(ok)
        self.assertEqual(bodies[0]['avatar_url'], DEFAULT_AVATAR)

    def test_unreachable_webhook_returns_false(self):
        d = makeDiscord({'webhook_url': 'http://127.0.0.1:9/none', 'avatar_url': ''})
        self.assertFalse(d.notify('x'))


if __name__ == '__main__':
    unittest.main()
