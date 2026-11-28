"""Two calls to the same API route must not freeze the web server.

Each API route runs one call at a time (a per-route lock). The lock used to be taken
on Tornado's main loop thread, so a second call to a route that was still busy (a
search waiting 30 s on a dead provider) blocked the whole loop: every page, static
file and other API call hung until the first call finished.
"""
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tornado.httpclient import AsyncHTTPClient
from tornado.testing import AsyncHTTPTestCase, gen_test
from tornado.web import Application

import couchpotato.api  # noqa: F401  (the package re-binds the name `api`)
cpapi = sys.modules['couchpotato.api']


class ApiLockTest(AsyncHTTPTestCase):

    def get_app(self):
        # api.py captures the loop at import time; point it at this test's loop.
        self._old_loop = cpapi.main_ioloop
        cpapi.main_ioloop = self.io_loop
        self.running = 0
        self.max_running = 0
        self.guard = threading.Lock()

        def slow(**kwargs):
            with self.guard:
                self.running += 1
                self.max_running = max(self.max_running, self.running)
            time.sleep(1.5)
            with self.guard:
                self.running -= 1
            return {'success': True}

        cpapi.addApiView('test.slow', slow)
        cpapi.addApiView('test.fast', lambda **kwargs: {'success': True})
        return Application([(r'/api/(.*)', cpapi.ApiHandler)])

    def tearDown(self):
        for route in ('test.slow', 'test.fast'):
            cpapi.api.pop(route, None)
            cpapi.api_locks.pop(route, None)
        cpapi.main_ioloop = self._old_loop
        super().tearDown()

    @gen_test(timeout = 15)
    def test_busy_route_does_not_block_other_requests(self):
        client = AsyncHTTPClient()
        first = client.fetch(self.get_url('/api/test.slow'), request_timeout = 10)
        second = client.fetch(self.get_url('/api/test.slow'), request_timeout = 10)

        start = time.time()
        fast = yield client.fetch(self.get_url('/api/test.fast'), request_timeout = 10)
        fast_took = time.time() - start

        self.assertEqual(fast.code, 200)
        self.assertLess(fast_took, 1.0, 'an unrelated API call waited on a busy route')

        results = yield [first, second]
        for r in results:
            self.assertEqual(r.code, 200)
            self.assertIn(b'"success": true', r.body)

        # The per-route rule still holds: the two slow calls ran one after the other.
        self.assertEqual(self.max_running, 1)
        self.assertGreaterEqual(time.time() - start, 2.9)


if __name__ == '__main__':
    unittest.main()
