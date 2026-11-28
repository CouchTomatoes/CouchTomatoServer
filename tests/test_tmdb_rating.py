"""
Tests for TheMovieDb.tmdbRating (board #107): the score the Search results page shows on each poster.
It is TMDB's own vote average, stored as 'tmdb_rating' and never as 'rating': automation's isMinimalMovie
compares 'rating' with numbers, so a dict there without an 'imdb' key would raise TypeError on Python 3.
Run from the repo root:  python3 -m unittest discover -s tests
"""
import os
import sys
import unittest

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, 'libs'))

from couchpotato.core.media.movie.providers.info.themoviedb import TheMovieDb  # noqa: E402


def rating(movie):
    return TheMovieDb.__new__(TheMovieDb).tmdbRating(movie)


class TmdbRatingTest(unittest.TestCase):

    def test_average_and_votes(self):
        self.assertEqual(rating({'vote_average': 8.163, 'vote_count': 6512}), [8.2, 6512])

    def test_no_votes_is_none(self):
        # an unreleased film: TMDB says 0.0 from 0 votes, which is "no score", not a score of 0
        self.assertIsNone(rating({'vote_average': 0.0, 'vote_count': 0}))
        self.assertIsNone(rating({}))

    def test_junk_is_none(self):
        self.assertIsNone(rating({'vote_average': 'n/a', 'vote_count': 3}))
        self.assertIsNone(rating({'vote_average': None, 'vote_count': None}))


if __name__ == '__main__':
    unittest.main()
