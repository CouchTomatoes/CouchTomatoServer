"""
Tests for couchpotato/core/plugins/log/problems.py: Logs -> Problems groups the same failure into
one card with a count, keeps only the last N hours, and reads the year-less log time correctly.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import os
import sys
import unittest
from datetime import datetime

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.plugins.log.problems import groupProblems, parseTime, splitMessage, groupKey, shortSource  # noqa: E402

NOW = datetime(2026, 11, 28, 12, 0, 0)
MAGNET = '[couchpotato.core.media._base.providers.torrent.magnetdl] Failed to open url https://www.magnetdl.com/%s/: NameResolutionError'


def line(time, kind, message):
    return {'time': time, 'type': kind, 'message': message}


class ParseTimeTest(unittest.TestCase):

    def test_this_year(self):
        self.assertEqual(parseTime('11-28 09:30:00', NOW), datetime(2026, 11, 28, 9, 30))

    def test_december_line_read_in_january_is_last_year(self):
        self.assertEqual(parseTime('12-31 23:59:00', datetime(2027, 1, 1, 0, 5)), datetime(2026, 12, 31, 23, 59))

    def test_garbage_is_none(self):
        self.assertIsNone(parseTime('UNKNOWN', NOW))


class SplitTest(unittest.TestCase):

    def test_source_and_title(self):
        self.assertEqual(splitMessage('[core.plugins.renamer] Moved "X"'), ('core.plugins.renamer', 'Moved "X"', ''))

    def test_traceback_title_and_exception_detail(self):
        msg = '[x.providers.base] Failed to parsing CouchPotatoApi: Traceback (most recent call last):\n  File "a.py", line 3\nValueError: bad json\n'
        self.assertEqual(splitMessage(msg), ('x.providers.base', 'Failed to parsing CouchPotatoApi', 'ValueError: bad json'))

    def test_same_failure_different_urls_and_ids_share_a_key(self):
        a = groupKey('m', 'Failed to open url https://magnetdl.com/a/1?x=2: 403')
        b = groupKey('m', 'Failed to open url https://magnetdl.com/zz/99: 403')
        self.assertEqual(a, b)
        self.assertNotEqual(a, groupKey('m', 'Failed to open url https://apibay.org/q: 403'))
        self.assertNotEqual(a, groupKey('other', 'Failed to open url https://magnetdl.com/a/1: 403'))

    def test_object_addresses_share_a_key(self):
        self.assertEqual(groupKey('m', "API log: {'_request': <ApiHandler object at 0x108c7b550>}"),
                         groupKey('m', "API log: {'_request': <ApiHandler object at 0x108c73490>}"))

    def test_short_source(self):
        self.assertEqual(shortSource('couchpotato.core.media._base.providers.torrent.magnetdl'), 'torrent.magnetdl')
        self.assertEqual(shortSource('couchpotato.core.plugins.renamer'), 'plugins.renamer')


class GroupTest(unittest.TestCase):

    def test_groups_counts_and_sorts_newest_first(self):
        lines = [
            line('11-28 10:00:00', 'ERROR', MAGNET % 'a'),
            line('11-28 11:58:00', 'ERROR', MAGNET % 'b'),
            line('11-28 11:00:00', 'WARNING', '[automation.imdb] Failed to get watchlist: 403'),
            line('11-28 11:59:00', 'INFO', '[core.plugins.renamer] Moved "X"'),
            line('11-28 11:59:30', 'DEBUG', '[x] noise'),
        ]
        got = groupProblems(lines, NOW)
        self.assertEqual([(g['source'], g['count'], g['type']) for g in got],
                         [('torrent.magnetdl', 2, 'ERROR'), ('automation.imdb', 1, 'WARNING')])
        self.assertEqual(got[0]['last'], '11-28 11:58:00')
        self.assertEqual(got[0]['first'], '11-28 10:00:00')
        self.assertEqual(got[0]['last_ago'], 120)
        self.assertEqual(len(got[0]['lines']), 2)
        self.assertEqual(got[0]['title'], 'Failed to open url www.magnetdl.com: NameResolutionError')  # host, not the long URL

    def test_older_than_window_is_left_out(self):
        lines = [line('11-27 11:00:00', 'ERROR', MAGNET % 'a'), line('11-28 11:00:00', 'ERROR', '[a] b')]
        self.assertEqual([g['source'] for g in groupProblems(lines, NOW, hours = 24)], ['a'])
        self.assertEqual(len(groupProblems(lines, NOW, hours = 48)), 2)

    def test_lines_are_capped_keeping_the_newest(self):
        lines = [line('11-28 11:%02d:00' % i, 'ERROR', MAGNET % i) for i in range(30)]
        got = groupProblems(lines, NOW)
        self.assertEqual(got[0]['count'], 30)
        self.assertEqual(len(got[0]['lines']), 20)
        self.assertEqual(got[0]['lines'][-1]['time'], '11-28 11:29:00')

    def test_nothing_is_empty(self):
        self.assertEqual(groupProblems([], NOW), [])


if __name__ == '__main__':
    unittest.main()
