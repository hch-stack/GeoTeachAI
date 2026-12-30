"""Render every approved economy/indicator pair against the original CSV rows."""
import csv
import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring
from print_svg import print_svg
import studio_regions as regions

def read(file):
    return json.loads(Path(file+'.json').read_text())

class RegionMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo=read('geo/world')
        cls.overlay=read('overlay-world')
        cls.catalog=regions.configurations()

    def test_all_pairs(self):
        known={code for code,*_ in self.geo}
        self.assertEqual(len(self.catalog),137)
        self.assertEqual(sum(map(len,self.catalog.values())),235)
        for k,items in self.catalog.items():
            rows=read('api/'+k)
            with Path('samples/'+k+'.csv').open(encoding='utf-8-sig') as f:
                reader=csv.reader(f)
                fields=next(reader)
                self.assertEqual([row[:-7] for row in reader],rows)
            years={r[2] for r in rows}
            common=max(y for y in years if {r[1] for r in rows if r[2]==y}=={r[1] for r in rows})
            for i,item in enumerate(items):
                with self.subTest(key=k,column=i+3):
                    cfg=dict(item,id=k)
                    self.assertEqual(cfg['year'],common)
                    if k.startswith('RG'):
                        self.assertEqual(fields[i+3],cfg['metric']+'（'+cfg['unit']+'）')
                    svg,note,table=json.loads(regions.render(cfg,rows,self.geo,self.overlay))
                    self.assertEqual(table,[[r[0],r[1],common,r[i+3],cfg['unit']] for r in rows if r[2]==common and r[1] in known])
                    self.assertTrue(fromstring(svg).tag.endswith('svg'))
                    self.assertIn(cfg['credit'],svg)
                    self.assertIn('data-part="title"',svg)
                    self.assertIn('data-part="legend"',svg)
                    self.assertIn('配對',note)
                    if k in ('C34','C69','C98','RG16','RG33','RG84','RG41'):
                        self.assertTrue(fromstring(print_svg(svg)).tag.endswith('svg'))

    def test_reject_unsupported(self):
        cfg=dict(self.catalog['RG16'][1],id='RG16',layers=[])
        rows=read('api/RG16')
        self.assertEqual(cfg['kind'],'proportional')
        self.assertIn('空心',json.loads(regions.render(cfg,rows,self.geo,None))[0])
        for bad in (dict(cfg,kind='shade'),dict(cfg,layers=['cities','cities']),dict(cfg,year='1900'),dict(cfg,column=6)):
            with self.assertRaises(ValueError):regions.render(bad,rows,self.geo,self.overlay)
        with self.assertRaises(ValueError):regions.render(cfg,rows[:-1],self.geo,None)
