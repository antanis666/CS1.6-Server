from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import panel
from performance import Monitor, RustMonitor


@unittest.skipUnless(Path('monitor/target/release/cs16-monitor').is_file(),
                     'Build cs16-monitor first')
class RustTest(unittest.TestCase):
    def test_worker_and_panel(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            old = folder / 'samples-10.csv'
            old.touch()
            worker = RustMonitor(folder=folder)
            monitor = Monitor()
            try:
                monitor.cpu, monitor.ram = 13, 30
                for n, fps in enumerate([100]*5 + [60]):
                    monitor.history.append([n, fps])
                    monitor.frame = (n, 100)
                    worker.send(monitor)
                    worker.send(monitor)
                for _ in range(100):
                    if worker.latest and worker.latest['samples'] == 6:
                        break
                    time.sleep(.01)
                with patch.object(panel, 'worker', worker), patch.object(panel, 'running', return_value=True):
                    result = panel.action('performance', '')['rust']
                self.assertEqual(result['samples'], 6)
                self.assertEqual(result['drops'], 1)
                self.assertTrue(result['drop'])
                self.assertEqual(result['peak_mib'], 30)
                self.assertFalse(old.exists())
                self.assertEqual(sum(len(p.read_text().splitlines())-1 for p in folder.glob('*.csv')), 6)
            finally:
                worker.close()
            self.assertIsNone(worker.summary())
