"""
The 'category_media' tree index on a real CodernityDB. Its keys used to be str in a '32s' (bytes) record, so every
db.insert/update of a movie with a category_id crashed with "struct.error: argument for 's' must be a bytes object":
adding a movie into a category failed, and so did re-adding a movie already in the library ("Add" again from search,
which sent category_id=-1). Board card #36.
Run from the repo root:  PYTHONHASHSEED=0 python3 -m unittest discover -s tests
"""
import os
import shutil
import sys
import tempfile
import unittest
import uuid

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from CodernityDB.database import Database

from couchpotato.core.plugins.category.index import CategoryIndex, CategoryMediaIndex


class CategoryMediaIndexTest(unittest.TestCase):

    def setUp(self):
        self.path = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.path, 'db'))
        self.db.create()
        self.db.add_index(CategoryMediaIndex(self.db.path, 'category_media'))
        self.cats = [uuid.uuid4().hex for _ in range(3)]

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.path)

    def test_movie_with_a_category_can_be_inserted_and_found(self):
        for nr in range(40):
            self.db.insert({'_t': 'media', 'title': 'Movie %s' % nr, 'category_id': self.cats[nr % 3]})
        found = list(self.db.get_many('category_media', self.cats[1]))
        self.assertEqual(len(found), 13)
        self.assertEqual(len(list(self.db.get_many('category_media', self.cats[0].encode('utf-8')))), 14)

    def test_movie_moved_into_a_category_can_be_updated(self):
        m = self.db.insert({'_t': 'media', 'title': 'Arrival', 'category_id': None})
        doc = self.db.get('id', m['_id'])
        doc['category_id'] = self.cats[2]
        self.db.update(doc)
        self.assertEqual([x['_id'] for x in self.db.get_many('category_media', self.cats[2])], [m['_id']])

    def test_no_category_is_not_indexed(self):
        self.db.insert({'_t': 'media', 'title': 'Arrival', 'category_id': None})
        self.assertEqual(list(self.db.get_many('category_media', self.cats[0])), [])


class CategoryOrderIndexTest(unittest.TestCase):

    def setUp(self):
        self.path = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.path, 'db'))
        self.db.create()
        self.db.add_index(CategoryIndex(self.db.path, 'category'))

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.path)

    def test_order_saved_as_text_still_indexes_and_reindexes(self):
        self.db.insert({'_t': 'category', 'label': 'Kids', 'order': '0'})
        self.db.insert({'_t': 'category', 'label': 'Docs', 'order': 3})
        self.db.insert({'_t': 'category', 'label': 'Odd', 'order': 'x'})
        self.db.reindex()
        labels = [x['doc']['label'] for x in self.db.all('category', with_doc = True)]
        self.assertEqual(sorted(labels), ['Docs', 'Kids', 'Odd'])


if __name__ == '__main__':
    unittest.main()
