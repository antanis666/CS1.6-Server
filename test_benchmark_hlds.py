import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import benchmark_hlds as bench


class SamplingTest(unittest.TestCase):
    def simulate(self, bots, expected, telemetry=True):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            status = data / 'pbu_status.txt'
            perf = data / 'pbu_perf.txt'
            child = Mock(pid=os.getpid())
            child.poll.return_value = None
            tick = 0

            def advance(seconds):
                nonlocal tick
                tick += seconds
                if tick % 3 == 0:
                    status.write_text('32 90\nde_dust2\nnext\nserver\n' +
                                      '1 0 1 Bot\n' * bots)
                    os.utime(status, (tick, tick))
                    timing = data / 'lab_time.txt'
                    timing.write_text('23.5 2 300\n')
                    os.utime(timing, (tick, tick))
                    if telemetry:
                        perf.write_text(f'{tick * 100}\n')
                        os.utime(perf, (tick, tick))

            with patch('time.time', lambda: tick), patch('time.monotonic', lambda: tick), \
                    patch('time.sleep', advance):
                advance(0)
                return bench.sample(child, data, expected, 20)

    def test_scenarios(self):
        for bots in (0, 8, 16, 24, 32):
            result = self.simulate(bots, bots)
            self.assertEqual(result['median_fps'], 100)
            self.assertEqual(result['bots'], bots)
            self.assertEqual(result['peak_engine_frame_ms'], 23.5)
            self.assertEqual(result['frames_over_20ms'], 12)
            self.assertEqual(result['frames_observed'], 1800)

    def test_wrong_count(self):
        with self.assertRaisesRegex(RuntimeError, 'Expected 32'):
            self.simulate(16, 32)

    def test_missing_telemetry(self):
        with self.assertRaisesRegex(RuntimeError, 'Insufficient'):
            self.simulate(0, 0, False)
