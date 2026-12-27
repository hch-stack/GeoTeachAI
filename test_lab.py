import json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from spatial.lab import render, classify

class Lab(unittest.TestCase):
    def test_render_all(self):
        data=json.loads(Path('spatial/results.json').read_text())
        self.assertEqual(len(data['summary']),28)
        for a in data['summary']:
            result=json.loads(render(a['topic'],a['year'],a['km']))
            svg=ET.fromstring(result.pop('svg'))
            self.assertEqual(result,a)
            self.assertEqual(len(svg.findall('.//{*}circle')),a['total'])
        self.assertEqual(data['summary'][1]['near'],427)
        self.assertIn('427/651',Path('ready.txt').read_text())
    def test_reject(self):
        for p in [('quakes','2019',50),('volcano','2024',100),('x','all',200),('quakes','all',-1)]:
            with self.assertRaises(ValueError):classify([dict(plates_km=3)],*p)
        self.assertEqual(classify([dict(plates_km=100)],'quakes','all',100)[0]['near'],1)
    def test_co2(self):
        d=json.loads(Path('review/independent.json').read_text())
        self.assertEqual(len({r[0] for r in d['sample']}),411)
        for r in d['sample']:
            self.assertAlmostEqual(r[1]-r[2],r[3])
        self.assertEqual(round(sum(abs(r[3]) for r in d['sample'])/411,3),0.286)
        self.assertFalse(d['same_method_verified'])
