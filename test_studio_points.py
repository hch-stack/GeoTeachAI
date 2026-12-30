"""An independent check of the projected coordinates and CSV card coverage."""
import csv
import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring

from print_svg import print_svg
import studio_points as maps

def read(k):
    return json.loads(Path(k+'.json').read_text())

class PositionMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo=read('geo/world')
        cls.overlay=read('overlay-world')
        cls.catalog=maps.configurations()

    def test_projection(self):
        # Forward EPSG:8857 reference coordinates from PROJ with northing negated.
        self.assertEqual(maps.project(121,25),(11073443,-3160342))
        self.assertEqual(maps.project(137,80),(8101958,-8205603))
        self.assertEqual(maps.project(-160,-45),(-13148866,5466868))
        for p in [(181,0),(0,-91),(0,'nan')]:
            with self.assertRaises(ValueError):maps.project(*p)

    def test_matching_csv_and_svg(self):
        seen=set()
        for path in Path('samples').glob('*.csv'):
            with path.open(encoding='utf-8-sig') as f:
                data=csv.reader(f)
                header=next(data)
                if not any('經度' in col for col in header):continue
                key=path.stem
                seen.add(key)
                with self.subTest(key=key):
                    cfg=dict(self.catalog[key][0],id=key)
                    rows=read('api/'+key)
                    n=header.index('資料卡')
                    self.assertEqual(rows,[r[:n] for r in data])
                    svg,note,table=json.loads(maps.render(cfg,rows,self.geo,self.overlay))
                    self.assertTrue(fromstring(svg).tag.endswith('svg'))
                    self.assertIn('data-part="title"',svg)
                    self.assertIn(cfg['credit'],svg)
                    if key.startswith('CL'):
                        self.assertEqual(len(table)*12,len(rows))
                        self.assertIn('非測站',svg)
                    else:self.assertEqual(len(table),len(rows))
                    if cfg['kind']=='extent':
                        self.assertIn('非實際形狀',svg)
                        self.assertIn('非實際形狀',note)
                    if cfg['kind']=='route':
                        self.assertIn('取樣路線',svg)
                        self.assertIn('起點',svg)
                    if key in ('CL01','PH16','HT01','ZE01','T3903','EQ01'):
                        self.assertTrue(fromstring(print_svg(svg)).tag.endswith('svg'))
        self.assertEqual(seen,set(self.catalog))

    def test_block_bad_combinations(self):
        cfg=dict(self.catalog['T3903'][0],id='T3903')
        rows=read('api/T3903')
        self.assertEqual(rows[0][3],'0900')
        for bad in [dict(cfg,layers=['rivers']),dict(cfg,layers=['cities']*2),dict(cfg,kind='route')]:
            with self.assertRaises(ValueError):maps.render(bad,rows,self.geo,self.overlay)
        with self.assertRaises(ValueError):maps.render(cfg,rows[1:],self.geo,self.overlay)
        with self.assertRaises(ValueError):maps.render(cfg,rows,self.geo,read('overlay-tw'))
