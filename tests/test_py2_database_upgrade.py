"""#91: a CouchPotato (Python 2) database opens in CouchTomato.

The fixture is a real database written by CouchPotato 7260c12f on python:2.7 (3 movies added through movie.add,
18 profiles, 12 qualities, 1 category "Kids", 28 properties): its id index files plus two index code files, one of
them with the Python 2 ``from itertools import izip`` that stops Python 3 from loading it.
"""
import binascii
import marshal
import os
import shutil
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'libs'))
sys.path.insert(0, ROOT)

from CodernityDB.database import Database
from couchpotato.core.migration import py2db, py2marshal

FIXTURE = os.path.join(ROOT, 'tests', 'fixtures', 'couchpotato_py2_database.tar.gz')

# marshal.dumps(d, 2) on Python 2.7 for
# {'title': 'The Matrix', 'uni': u'Am\xe9lie', 'big': 10**20, 'neg': -5, 'f': 1.5, 'none': None, 'ok': True,
#  'list': ['title', 'title'], 'tup': (1, 'x'), 'utf8': 'Am\xc3\xa9lie', 'latin': 'caf\xe9'}
PY2_BYTES = binascii.unhexlify(
    '7b74050000006c6174696e7304000000636166e97403000000747570280200000069010000007401000000787404000000757466387307'
    '000000416dc3a96c696574040000006e6f6e654e74020000006f6b5474050000007469746c65730a000000546865204d61747269787403'
    '0000006e656769fbffffff74010000006667000000000000f83f74040000006c6973745b020000005206000000520600000074030000006269'
    '676c0500000000002046b5783a5e56007403000000756e697507000000416dc3a96c696530')


class Py2MarshalTest(unittest.TestCase):

    def test_python3_marshal_cannot_read_it(self):
        # Calibration: the reason py2marshal exists. If this ever passes, Python 3 learned the format again.
        with self.assertRaises(ValueError):
            marshal.loads(PY2_BYTES)

    def test_decodes_every_type_to_python3(self):
        self.assertEqual(py2marshal.loads(PY2_BYTES), {
            'title': 'The Matrix', 'uni': 'Am\xe9lie', 'big': 10 ** 20, 'neg': -5, 'f': 1.5, 'none': None,
            'ok': True, 'list': ['title', 'title'], 'tup': (1, 'x'), 'utf8': 'Am\xe9lie', 'latin': 'caf\xe9'})

    def test_detects_python2_index_header(self):
        self.assertTrue(py2marshal.is_py2(PY2_BYTES[:8]))
        self.assertFalse(py2marshal.is_py2(marshal.dumps({'name': 'id'})[:8]))


class Py2DatabaseUpgradeTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with tarfile.open(FIXTURE) as t:
            t.extractall(self.tmp)
        self.db_path = os.path.join(self.tmp, 'database')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors = True)

    def test_plain_open_fails_on_the_fixture(self):
        # Calibration: without the upgrade the database does not open on Python 3.
        self.assertTrue(py2db.is_py2_database(self.db_path))
        with self.assertRaises(Exception):
            db = Database(self.db_path)
            db.open()
            list(db.all('id'))

    def test_upgrade_copies_every_document(self):
        copied, kept = py2db.upgrade(self.db_path, Database)
        self.assertEqual(copied, 62)
        self.assertEqual([n for n in os.listdir(self.tmp) if n.startswith('database_py2_')], [os.path.basename(kept)])
        self.assertTrue(os.path.isfile(os.path.join(kept, 'id_stor')))   # original kept, read folder gone
        self.assertFalse(py2db.is_py2_database(self.db_path))

        db = Database(self.db_path)
        db.open()
        try:
            docs = list(db.all('id'))
            by_type = {}
            for d in docs:
                by_type.setdefault(d['_t'], []).append(d)
            self.assertEqual({k: len(v) for k, v in by_type.items()},
                             {'property': 28, 'quality': 12, 'profile': 18, 'media': 3, 'category': 1})

            titles = sorted(m['title'] for m in by_type['media'])
            self.assertEqual(titles, ['Avatar', 'Inception', 'The Matrix'])
            matrix = [m for m in by_type['media'] if m['title'] == 'The Matrix'][0]
            self.assertEqual(matrix['identifiers'], {'imdb': 'tt0133093'})
            self.assertEqual(matrix['info']['year'], 1999)
            self.assertEqual(matrix['_id'], b'84dcdd2a102a4fd784ba4222f5c78d4a')   # original id, bytes like a new doc

            # Links survive: every movie's profile_id is a copied profile, fetched by that id.
            profile_ids = {p['_id'].decode() for p in by_type['profile']}
            for m in by_type['media']:
                self.assertIn(m['profile_id'], profile_ids)
                self.assertEqual(db.get('id', m['profile_id'])['_t'], 'profile')

            self.assertEqual(by_type['category'][0]['label'], 'Kids')

            # No bytes left anywhere in a document's data (_id/_rev are bytes in every Python 3 database).
            def walk(x):
                self.assertNotIsInstance(x, bytes)
                if isinstance(x, dict):
                    for k, v in x.items():
                        walk(k)
                        walk(v)
                elif isinstance(x, (list, tuple)):
                    for v in x:
                        walk(v)
            for d in docs:
                walk({k: v for k, v in d.items() if k not in ('_id', '_rev')})
        finally:
            db.close()

    def test_second_run_does_nothing(self):
        py2db.upgrade(self.db_path, Database)
        self.assertIsNone(py2db.upgrade(self.db_path, Database))
        self.assertEqual(len([n for n in os.listdir(self.tmp) if n.startswith('database_py2_')]), 1)

    def test_failed_copy_restores_the_original(self):
        class Broken(Database):
            def insert(self, data):
                raise RuntimeError('disk full')
        with self.assertRaises(RuntimeError):
            py2db.upgrade(self.db_path, Broken)
        self.assertTrue(py2db.is_py2_database(self.db_path))
        self.assertEqual([n for n in os.listdir(self.tmp) if n.startswith('database_py2_')], [])


if __name__ == '__main__':
    unittest.main()
