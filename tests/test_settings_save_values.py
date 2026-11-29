"""
settings.save with value=true / value=false / no value (card #150).

The API's request parser (couchpotato/core/helpers/request.py getParams) turns the text
"true"/"false" into a Python bool. saveView then called .encode() on it and the request died
with "'bool' object has no attribute 'encode'" (Pi4 log 2026-11-28 13:04). A missing value
(None) died the same way. The request goes through the real parser here, as from the web.
Run from the repo root:  PYTHONHASHSEED=0 python3 -m unittest discover -s tests
"""
import os
import shutil
import sys
import tempfile
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.helpers.request import getParams  # noqa: E402
from couchpotato.core.settings import Settings  # noqa: E402


class SettingsSaveValuesTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.file = os.path.join(self.dir, 'settings.conf')
        self.settings = Settings()
        self.settings.setFile(self.file)
        self.settings.addSection('core')
        self.settings.setDefault('core', 'show_wizard', '1')

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors = True)

    def save(self, **query):
        """What ApiHandler does: the query string through getParams, then the view."""
        return self.settings.saveView(**getParams(query))

    def saved(self):
        with open(self.file) as f:
            return [line.strip() for line in f if line.startswith('show_wizard')]

    def test_true_and_false_are_saved_as_1_and_0(self):
        self.assertEqual(self.save(section = 'core', name = 'show_wizard', value = 'false'), {'success': True})
        self.assertEqual(self.saved(), ['show_wizard = 0'])
        self.assertFalse(self.settings.get('show_wizard', section = 'core', type = 'bool'))

        self.assertEqual(self.save(section = 'core', name = 'show_wizard', value = 'true'), {'success': True})
        self.assertEqual(self.saved(), ['show_wizard = 1'])
        self.assertTrue(self.settings.get('show_wizard', section = 'core', type = 'bool'))

    def test_text_values_are_unchanged(self):
        self.assertEqual(self.save(section = 'core', name = 'show_wizard', value = '0'), {'success': True})
        self.assertEqual(self.saved(), ['show_wizard = 0'])

    def test_missing_value_is_refused_without_a_crash(self):
        self.settings.save()
        before = self.saved()
        res = self.save(section = 'core', name = 'show_wizard')
        self.assertEqual(res['success'], False)
        self.assertEqual(self.saved(), before)


if __name__ == '__main__':
    unittest.main()
