"""
toUnicode(bytes) must return the decoded text, not the "b'...'" repr (card #151).

On Py2, unicode(bytes) decoded the bytes. On Py3, str(bytes) never raises: it returns the
literal "b'caf\\xc3\\xa9'" repr, so toUnicode never reached its decode fallbacks and every
caller got the repr. Substring checks on ASCII text still matched by accident; anything with
a newline, a quote or a non-ASCII letter did not, and json.loads() failed outright.
Run from the repo root:  PYTHONHASHSEED=0 python3 -m unittest discover -s tests
"""
import json
import os
import sys
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.helpers.encoding import toUnicode, ss, simplifyString, toSafeString  # noqa: E402


class ToUnicodeBytesTest(unittest.TestCase):

    def test_utf8_bytes_are_decoded(self):
        self.assertEqual(toUnicode('Amélie\n'.encode('utf-8')), 'Amélie\n')

    def test_never_returns_the_repr(self):
        out = toUnicode(b'nothing found!')
        self.assertEqual(out, 'nothing found!')
        self.assertFalse(out.startswith("b'"))

    def test_json_from_urlopen_bytes(self):
        # urlopen() returns bytes; callers do json.loads(toUnicode(data)).
        raw = json.dumps({'title': 'Léon', 'year': 1994}).encode('utf-8')
        self.assertEqual(json.loads(toUnicode(raw)), {'title': 'Léon', 'year': 1994})

    def test_bytearray(self):
        self.assertEqual(toUnicode(bytearray(b'abc')), 'abc')

    def test_latin1_bytes_fall_back_without_crashing(self):
        out = toUnicode('Café crème déjà vu à la carte'.encode('latin-1'))
        self.assertIsInstance(out, str)
        self.assertFalse(out.startswith("b'"))
        self.assertIn('Caf', out)

    def test_explicit_encoding_still_used(self):
        self.assertEqual(toUnicode('Café'.encode('latin-1'), 'latin-1'), 'Café')

    def test_str_and_other_types_unchanged(self):
        self.assertEqual(toUnicode('x'), 'x')
        self.assertEqual(toUnicode(5), '5')

    def test_ss_of_bytes_round_trips(self):
        # ss() goes through toUnicode; it used to return b"b'...'".
        self.assertEqual(ss('Léon'.encode('utf-8')).decode('utf-8'), 'Léon')

    def test_string_helpers_on_bytes(self):
        self.assertEqual(toSafeString(b'The Matrix (1999)'), 'The Matrix (1999)')
        self.assertEqual(simplifyString('The Matrix'), 'the matrix')


if __name__ == '__main__':
    unittest.main()
