import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import leaderboard
import performance
from benchmark import EVENT


class CacheTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_archive_rotation_and_partial_lines(self):
        for i in range(300):
            path = self.folder / f'L{i}.log'
            path.write_text(EVENT)
        with patch.object(leaderboard, 'parse', wraps=leaderboard.parse) as parse:
            def kills():
                return leaderboard.leaderboard(self.folder)['players'][0]['kills']

            self.assertEqual(kills(), 300)
            self.assertEqual(kills(), 300)
            self.assertEqual(parse.call_count, 300)
            path.write_text(EVENT * 2 + EVENT.rstrip())
            self.assertEqual(kills(), 301)
            self.assertEqual(parse.call_count, 301)
            with path.open('a') as stream:
                stream.write('\n')
            self.assertEqual(kills(), 302)
            path.unlink()
            self.assertEqual(kills(), 299)
            self.assertNotIn(path, leaderboard._cache)
            self.assertEqual(parse.call_count, 302)

    def test_error_tail_update(self):
        path = self.folder / 'L1.log'
        path.write_text('error one\n')
        self.assertEqual(performance.errors(self.folder), ['L1.log  error one'])
        with patch.object(Path, 'open', side_effect=AssertionError):
            self.assertEqual(performance.errors(self.folder), ['L1.log  error one'])
        path.write_text('normal\nfatal two\n')
        self.assertEqual(performance.errors(self.folder), ['L1.log  fatal two'])
        path.unlink()
        self.assertEqual(performance.errors(self.folder), [])
