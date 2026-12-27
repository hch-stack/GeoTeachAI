from pathlib import Path
import unittest, json
from spatial.groups36 import compare

class SingleEntry(unittest.TestCase):
    def test_compare(self):
        rows=json.loads(Path('spatial/points35.json').read_text())['rows']
        svg,notes=compare(rows,50)
        self.assertEqual([len(n.split('、')) for n in notes],[6,12,2])
        for value in ('25.550','28.050'):
            self.assertIn(value,svg)
        for km in (0,1,500,3.2):
            with self.assertRaises(ValueError):
                compare(rows,km)
        with self.assertRaises(ValueError):
            compare(rows[:-1],100)

    def test_entry(self):
        body=Path('spatial/inquiry36.txt').read_text()
        self.assertIn(body,Path('ready.txt').read_text())
        self.assertIn("估計月雨量 mm",Path("ready.txt").read_text())
        self.assertIn("建成區2993格(16.7104%)",body)
        for a in json.loads(Path('spatial/areas35.json').read_text()):
            self.assertIn(a['reproduce'],body)
            self.assertIn('有效'+str(a['valid']),body)
        self.assertIn(Path('spatial/points35.txt').read_text(),body)
        self.assertIn('估計月雨量',body)

    def test_units(self):
        for f in Path('api/ready').glob('*.json'):
            for r in json.loads(f.read_text())['routes']:
                self.assertTrue(all(r['units'][k] for k in ('raw','calculation','display')),f)
                if r['params']['chart']=='climate':
                    self.assertIn('月雨量',r['units']['display'])
