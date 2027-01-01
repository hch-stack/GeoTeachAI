import csv
import json
from html import escape
import unittest
from xml.etree import ElementTree as ET

import farm42 as f


class Farm42(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (f.OUT/'index.html').read_text(encoding='utf8')
        cls.packet = json.loads((f.OUT/'index.json').read_bytes())
        cls.records = {r['id']:r for r in cls.packet['charts']}

    def test_primary_values(self):
        county = self.records['pineapple']['rows']
        self.assertEqual([r['value'] for r in county],
                         [124749302,113440276,116268921,105221622,100120404])
        for row, excess in zip(county, [0,1,1,0,0]):
            file = f.OUT.parent/'official'/f'twlocal602harvest{row["year"]}.csv'
            with file.open(encoding='utf-8-sig') as file_in:
                kg = [int(v['數值']) for v in csv.DictReader(file_in) if v['地區'].startswith('屏東縣')]
            self.assertEqual(len(kg), 23)
            self.assertEqual(sum(kg),row['value']+excess)
        peanut = self.records['peanut']
        self.assertEqual([(r['county'],r['value']) for r in peanut['rows']],
                         [('雲林縣',35007453),('彰化縣',7423920)])
        self.assertEqual(self.packet['peanut_xls'],peanut['rows'][0]['source']+'&isPrint=Y')
        self.assertIn(escape(self.packet['peanut_xls']),self.page)
        banana = self.records['banana']
        self.assertEqual((banana['field'],banana['unit']),('結實面積','公頃'))
        self.assertEqual((banana['rows'][0]['county'],banana['rows'][0]['value']),('屏東縣',4019.23))
        self.assertIn('收穫面積',banana['note'])

    def test_catalog_and_svg(self):
        self.assertEqual(len(self.records),8)
        self.assertEqual(len(list(f.OUT.glob('*.svg'))),16)
        for key,r in self.records.items():
            self.assertEqual(r,f.record(key))
            self.assertIn(f'id="{key}"',self.page)
            self.assertIn(f.section(r), self.page)
            if key in f.PINE:
                self.assertEqual([p['year'] for p in r['rows']],list(range(2021,2026)))
            for bw in (True,False):
                svg = (f.OUT/r['bw' if bw else 'svg'].split('/')[-1]).read_text(encoding='utf8')
                self.assertEqual(svg,f.render(r,bw))
                tree = ET.fromstring(svg)
                desc = tree.findtext('{*}desc')
                self.assertIn(f.NOTICE,desc)
                labels = [node.text for node in tree.findall('{*}text')]
                self.assertIn(r['unit'],''.join(labels))
                for row in r['rows']:
                    self.assertIn(row['source'],desc)
                    self.assertIn(f.fmt(row['value']),labels)
                if bw:
                    for node in tree.iter():
                        for key_attr in ('fill','stroke'):
                            if node.get(key_attr,'').startswith('#'):
                                self.assertEqual(len(set(node.get(key_attr)[1:])),1)
                if key in f.PINE:
                    pts = tree.findall('{*}circle')
                    self.assertEqual(len(pts),5)
                    low = 90 if key=='pineapple' else 30
                    for i,(p,row) in enumerate(zip(pts,r['rows'])):
                        self.assertEqual(float(p.get('cx')),230+i*178)
                        self.assertAlmostEqual((424-float(p.get('cy')))/7.2+low,row['value']/1e6,delta=.001)
                else:
                    bars = [v for v in tree.findall('{*}rect') if v.get('x')=='164']
                    self.assertEqual(len(bars),len(r['rows']))
                    for bar,row in zip(bars,r['rows']):
                        self.assertAlmostEqual(float(bar.get('width'))/670,
                                               row['value']/r['rows'][0]['value'],delta=.00001)


if __name__ == '__main__':
    unittest.main()
