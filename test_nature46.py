"""Regression checks for the eight offline physical geography exercises."""
import csv
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import nature46 as n


def rows(rec):
    with (n.ROOT/rec['csv']).open(encoding='utf-8-sig') as f:
        head, *values = csv.reader(f)
    if head != rec['fields']:
        raise ValueError('CSV 欄位不符')
    return values


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = json.loads((n.OUT/'index.json').read_bytes())

    def test_versions_and_provenance(self):
        self.assertEqual(len(self.items), 8)
        for rec in self.items:
            for path,digest in rec['inputs'].items():
                self.assertEqual(sha256((n.ROOT/path).read_bytes()).hexdigest(),digest)
            for mode in n.MODES:
                svg = (n.ROOT/rec[mode]).read_text(encoding='utf-8')
                root = ET.fromstring(svg)
                meta = json.loads(root.findtext('{*}metadata'))
                self.assertEqual(meta['urls'], rec['urls'])
                self.assertEqual('answer' in meta, mode!='practice')
                self.assertEqual(rec['answer'] in svg, mode!='practice')
                for key in ('question','period','limit','source','method'):
                    self.assertIn(rec[key], ''.join(t.text for t in root.iterfind('{*}text')))
                if mode != 'svg':
                    for color in re.findall(r'#[a-f0-9]{6}', svg):
                        self.assertEqual(color[1:],color[1:3]*3)

    def test_profile_coordinates_and_height(self):
        for rec in self.items[:3]:
            grid = json.loads((n.ROOT/next(iter(rec['inputs']))).read_bytes())
            samples = rows(rec)
            elev = []
            for row in samples:
                lon,lat,z = map(float,row)
                i,j = [round((value-grid[origin])/grid['step']) for value,origin in [(lon,'x0'),(lat,'y0')]]
                self.assertEqual(z,grid['rows'][j][i])
                elev.append(z)
            self.assertIn(f'{max(elev)-min(elev):,.0f} m',rec['answer'])
            svg = ET.parse(n.ROOT/rec['svg'])
            points = svg.find('{*}polyline').get('points').split()
            self.assertEqual(len(points),len(samples))
            ys = [float(p.split(',')[1]) for p in points]
            self.assertEqual(elev.index(max(elev)),ys.index(min(ys)))
            self.assertEqual(elev.index(min(elev)),ys.index(max(ys)))

    def test_classes(self):
        for rec in self.items[3:7]:
            grid = (n.ROOT/next(iter(rec['inputs']))).read_text().splitlines()
            w,s,e,north,d = n.nature42.GRIDS[rec['id']]
            values = rows(rec)
            self.assertEqual(len(ET.parse(n.ROOT/rec['svg']).findall('{*}rect')),len(values)+1)
            for x,y,code,name in values:
                i,j = int((float(x)-w)/d), int((north-float(y))/d)
                self.assertEqual(code,grid[j][i])
                self.assertNotEqual(code,'0')
                self.assertEqual(dict(rec['categories'])[int(code)],name)
        with self.assertRaises(ValueError):
            n.section('taiwan','缺值',30,range(0,5),'?')

    def test_plate_distance(self):
        rec = self.items[-1]
        with (n.ROOT/'spatial/quakes-distance.csv').open(encoding='utf-8-sig') as f:
            data = list(csv.DictReader(f))
        for year,count,total,percent in rows(rec):
            selected = [float(r['plates_km']) for r in data if r['year']==year]
            self.assertEqual(len(selected),int(total))
            self.assertEqual(sum(x<=100 for x in selected),int(count))
            self.assertEqual(f'{100*int(count)/int(total):.2f}',percent)
        self.assertIn('427 ÷ 651 ≈ 65.59%',rec['answer'])

    def test_page_links_and_rebuild(self):
        for name in ('index','practice'):
            page = (n.OUT/(name+'.html')).read_text(encoding='utf-8')
            self.assertEqual(page.count('<table>'),len(self.items))
            if name=='practice':
                self.assertTrue(all(rec['answer'] not in page for rec in self.items))
            for url in re.findall(r'(?:src|href)="([^"]+)"',page):
                if url.startswith('#'):
                    self.assertIn(f'id="{url[1:]}"',page)
                elif not url.startswith('https://'):
                    self.assertTrue((n.OUT/re.split('[?#]',unescape(url))[0]).is_file(),url)
        with TemporaryDirectory() as tmp:
            with patch.object(n,'OUT',Path(tmp)):
                self.assertEqual(n.publish(),self.items)
            self.assertEqual({p.name:p.read_bytes() for p in Path(tmp).iterdir()},
                             {p.name:p.read_bytes() for p in n.OUT.iterdir()})

if __name__=='__main__':
    unittest.main()
