"""Growl sends real GNTP packets (REGISTER then NOTIFY) to a listener, using the pip `gntp` package."""
import os
import socket
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gntp

from couchpotato.core.notifications import growl
from couchpotato.core.notifications.growl import Growl


class FakeGrowl(object):
    """Accepts GNTP connections and answers -OK, keeping every packet it got."""

    def __init__(self):
        self.packets = []
        self.sock = socket.socket()
        self.sock.bind(('127.0.0.1', 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            data = b''
            conn.settimeout(3)
            try:
                while not data.endswith(b'\r\n\r\n'):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
            except socket.timeout:
                pass
            self.packets.append(data.decode('utf-8', 'replace'))
            conn.sendall(b'GNTP/1.0 -OK NONE\r\nResponse-Action: OK\r\n\r\n')
            conn.close()

    def close(self):
        self.sock.close()


class GrowlGntpTest(unittest.TestCase):

    def test_pip_gntp_is_used(self):
        # The vendored libs/gntp copy was removed; the import must resolve to site-packages.
        self.assertNotIn(os.sep + 'libs' + os.sep, gntp.__file__)

    def test_register_then_notify_reach_the_listener(self):
        server = FakeGrowl()
        self.addCleanup(server.close)
        conf = {'hostname': '127.0.0.1', 'port': server.port, 'password': ''}
        g = Growl.__new__(Growl)
        g.registered = False
        g.growl = None
        g.conf = lambda key, *a, **kw: conf.get(key)
        g.getNotificationImage = lambda size: 'https://example.invalid/icon.png'
        g.default_title = 'CouchTomato'

        with mock.patch.object(growl.log, 'error') as err:
            self.assertTrue(g.notify('Snatched Big Buck Bunny'))
        err.assert_not_called()

        self.assertEqual(len(server.packets), 2, server.packets)
        self.assertTrue(server.packets[0].startswith('GNTP/1.0 REGISTER'), server.packets[0])
        self.assertIn('Application-Name: CouchTomato', server.packets[0])
        self.assertTrue(server.packets[1].startswith('GNTP/1.0 NOTIFY'), server.packets[1])
        self.assertIn('Notification-Text: Snatched Big Buck Bunny', server.packets[1])


if __name__ == '__main__':
    unittest.main()
