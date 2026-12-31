from pathlib import Path
import hashlib
import json
import subprocess
import unittest
from urllib.parse import urlsplit

class Composition(unittest.TestCase):
    def test_language_and_constraints(self):
        subprocess.run(['node','workshop/test-compose.cjs'],check=True)

    def test_layer_integrity(self):
        for name in ['gis/index.json','spatial/layers.json']:
            d=json.loads(Path(name).read_bytes())
            root=Path(name).parent
            for key,item in (d['layers'] if 'layers' in d else {'plates':d['plates']}).items():
                data=(root/(key+'.geojson')).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(),item['sha256'])

    def test_lookup(self):
        centers=json.loads(Path('outlines/centers.json').read_bytes())
        self.assertEqual(centers['玉山']['xy'],[120.95727,23.47])
        self.assertNotEqual(centers['玉山']['xy'],centers['玉山氣象站467550']['xy'])
        for name,c in centers.items():
            x,y=c['xy']
            self.assertTrue(-180<=x<=180 and -90<=y<=90)
            self.assertIn('https:',c['source'])
        for path in ['index.html','outlines/start.txt','START.md']:
            self.assertIn('outlines/compose.txt',Path(path).read_text())
        for line in Path('outlines/compose.txt').read_text().splitlines():
            for token in line.split():
                if token.startswith('https://hch-stack.github.io/GeoTeachAI/'):
                    self.assertTrue(Path(urlsplit(token).path.removeprefix('/GeoTeachAI/')).is_file(),token)
