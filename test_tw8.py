"""Audit Taiwan overlay questions against immutable local source records."""
import csv
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import unittest
from xml.etree.ElementTree import fromstring
from workshop.tw8 import draw_tw

data=json.loads(Path('workshop/tw8.json').read_text())

class OverlayTests(unittest.TestCase):
    def test_census(self):
        with open('library/data/taiwan/TWPD2024.csv',encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(data['counties']),19)
        for k,c in data['counties'].items():
            group=[r for r in rows if r['name'].startswith(c['name'])]
            self.assertTrue(all(r['code'].startswith(k) for r in group))
            population=sum(int(r['population']) for r in group)
            area=sum(Decimal(r['area_km2']) for r in group)
            self.assertEqual((c['population'],c['area'],c['density']),(population,float(area),round(population/area)))
        for east,west in [('10015','10007'),('10014','10009')]:
            a,b=[data['counties'][k] for k in (east,west)]
            self.assertGreater(a['high']/a['cells'],b['high']/b['cells'])
            self.assertLess(a['density'],b['density'])

    def test_sources(self):
        q=data['event']
        self.assertEqual(q['local'][:10],'2024-04-03')
        self.assertEqual(datetime.fromisoformat(q['local']),datetime.fromisoformat(q['utc']))
        events=json.loads(Path('spatial/quakes.geojson').read_text())['features']
        row=next(r for r in events if r['properties']['id']=='us7000m9g4')
        self.assertTrue(row['properties'].items()<=q.items())
        self.assertEqual(row['geometry']['coordinates'],q['lonlat'])
        self.assertEqual(data['relief'],json.loads(Path('workshop/tw_ranges.json').read_text()))
        rivers=json.loads(Path('workshop/nature.json').read_text())['tw_rivers']['points']
        for key in ('beinan','zhuoshui'):
            self.assertEqual(data['points'][key],rivers[key])

    def test_print(self):
        for form,answer in [('A','濁水溪'),('B','卑南溪')]:
            for style in ['color','bw']:
                for mode in ['key','quiz','blank']:
                    svg=draw_tw(data,form,mode,style)
                    root=fromstring(svg)
                    self.assertEqual(root.get('viewBox'),'0 0 1120 792')
                    self.assertEqual(answer in svg,mode=='key')
                    self.assertEqual('>R<' in svg,mode!='blank')
                    if style=='bw':
                        for ink in re.findall('#([a-f0-9]{3,6})"',svg):
                            self.assertEqual(ink,ink[:len(ink)//3]*3)
