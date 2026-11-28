"""put.io tus uploads go through the pip `tus.py` package and send the file's exact bytes.

Proved by hand against a real tusd server (PR body); this runs the same path against a minimal
tus 1.0 server in a thread: POST creates the upload, PATCH writes it.
"""
import base64
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tus

from pio import api


class FakeTus(BaseHTTPRequestHandler):
    uploads = {}
    created = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        meta = {}
        for part in self.headers.get('Upload-Metadata', '').split(','):
            if part.strip():
                k, v = part.strip().split(' ')
                meta[k] = base64.b64decode(v).decode('utf-8')
        FakeTus.created.append({'auth': self.headers.get('Authorization'), 'meta': meta,
                                'length': int(self.headers['Upload-Length'])})
        uid = str(len(FakeTus.created))
        FakeTus.uploads[uid] = b''
        self.send_response(201)
        self.send_header('Location', 'http://127.0.0.1:%d/files/%s' % (self.server.server_port, uid))
        self.send_header('Tus-Resumable', '1.0.0')
        self.end_headers()

    def do_PATCH(self):
        uid = self.path.rsplit('/', 1)[1]
        body = self.rfile.read(int(self.headers['Content-Length']))
        FakeTus.uploads[uid] += body
        self.send_response(204)
        self.send_header('Upload-Offset', str(len(FakeTus.uploads[uid])))
        self.send_header('Tus-Resumable', '1.0.0')
        self.end_headers()


class PutioTusUploadTest(unittest.TestCase):

    def setUp(self):
        FakeTus.uploads.clear()
        del FakeTus.created[:]
        self.server = HTTPServer(('127.0.0.1', 0), FakeTus)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.old_url = api.TUS_UPLOAD_URL
        api.TUS_UPLOAD_URL = 'http://127.0.0.1:%d/files/' % self.server.server_port

        class Client(object):
            access_token = 'tok123'
        self.File = api._File if hasattr(api, '_File') else api.File
        self.old_client = getattr(self.File, 'client', None)
        self.File.client = Client()

    def tearDown(self):
        api.TUS_UPLOAD_URL = self.old_url
        self.File.client = self.old_client
        self.server.shutdown()
        self.server.server_close()

    def test_pip_tus_is_used(self):
        self.assertNotIn(os.sep + 'libs' + os.sep, tus.__file__)

    def test_binary_file_arrives_byte_for_byte(self):
        data = bytes(range(256)) * 400  # not valid UTF-8: a text-mode open() would fail
        fd, path = tempfile.mkstemp(suffix='.torrent')
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        try:
            self.File.upload_tus(path, name='My Movie.torrent', parent_id=7)
        finally:
            os.remove(path)

        self.assertEqual(len(FakeTus.created), 1)
        created = FakeTus.created[0]
        self.assertEqual(created['auth'], 'token tok123')
        self.assertEqual(created['length'], len(data))
        self.assertEqual(created['meta']['name'], 'My Movie.torrent')
        self.assertEqual(created['meta']['parent_id'], '7')
        self.assertEqual(FakeTus.uploads['1'], data)


if __name__ == '__main__':
    unittest.main()
