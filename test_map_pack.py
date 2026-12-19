from pathlib import Path
import fnmatch
import hashlib
import unittest

import management


class PackTest(unittest.TestCase):
    def test_seed(self):
        base = Path('seed/server/cstrike')
        included = Path('Dockerfile.fastdl.dockerignore').read_text().splitlines()
        pack = set()
        for row in Path('config/gg.sha256').read_text().splitlines():
            checksum, name = row.split()
            pack.add(name)
            self.assertEqual(hashlib.sha256((base/name).read_bytes()).hexdigest(),checksum,name)
            self.assertTrue(any(fnmatch.fnmatchcase('!server/cstrike/'+name,pattern)
                                for pattern in included),name)
        maps = {Path(p).stem for p in pack if p.endswith('.bsp')}
        self.assertEqual(len(maps),39)
        for name in pack:
            if name.endswith('.res'):
                for resource in (base/name).read_text().splitlines():
                    self.assertIn(resource,pack,name)
        for code, start in management.PROFILES.items():
            path = base/f'pbu_{code}.txt'
            self.assertEqual(path.read_bytes(),(Path('config')/path.name).read_bytes())
            names = path.read_text().splitlines()
            self.assertEqual(names[0],start)
            self.assertEqual(len(names),len(set(names)))
            for name in names:
                self.assertTrue((base/'maps'/f'{name}.bsp').is_file(),name)
            if code=='gg':
                self.assertEqual(maps,set(names))
            else:
                self.assertTrue(maps.isdisjoint(names))
