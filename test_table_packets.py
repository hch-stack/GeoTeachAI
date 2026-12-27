import csv
import hashlib
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


def read(path):
    return json.loads(Path(path).read_text())


class Tables(unittest.TestCase):
    def test_tables(self):
        catalog = read('api/tables.json')['tables']
        cards = read('api/cards.json')
        keys = {f.stem for f in Path('samples').glob('*.csv')}
        self.assertEqual(keys,{f.stem for f in Path('api/tables').glob('*.json')})
        self.assertEqual(keys,{item['card'] for item in catalog})
        self.assertEqual(len(keys),len(catalog))
        html = Path('handoff.html').read_text()
        for item in catalog:
            key = item['card']
            with self.subTest(key=key):
                path = 'api/tables/'+key+'.json'
                self.assertIn('value="'+path+'"',html)
                self.assertEqual(item['packet'],'https://hch-stack.github.io/GeoTeachAI/'+path)
                packet = read(path)
                self.assertTrue(item.items() <= packet.items())
                source = Path('samples/'+key+'.csv')
                self.assertEqual(packet['sha256'],hashlib.sha256(source.read_bytes()).hexdigest())
                with source.open(encoding='utf-8-sig') as stream:
                    header,*rows = csv.reader(stream)
                self.assertEqual(packet['fields'],header[:-7])
                self.assertEqual(packet['count'],len(rows))
                self.assertEqual(packet['rows'],[row[:-7] for row in rows])
                self.assertTrue(set(packet['source']) <= set(cards[key]['links']))
                for row in rows:
                    self.assertEqual(row[-7:], [key,packet['period'],packet['unit'],packet['limit'],
                        ' '.join(packet['source']),packet['terms'],packet['credit']])
                self.assertEqual(packet['routes'],[{k:r[k] for k in ('title','params','url')}
                    for r in read('api/'+key+'-links.json')])

    def test_census(self):
        s = read('api/R3901-summary.json')
        self.assertEqual(sum(r[1] for r in s['rows']),27)
        self.assertEqual(sum(r[2] for r in s['rows']),read('api/comparison.json')['IBGE'])
        self.assertEqual(s['source'],read('api/cards.json')['R3901']['links'][0])
        self.assertEqual(s['python_chart'],read('api/R3901-links.json')[0]['url'])
        labels=[n.text for n in ET.parse('R3901.svg').iter('{http://www.w3.org/2000/svg}text')]
        self.assertEqual(labels[1:11:2],['São Paulo','Minas Gerais','Rio de Janeiro','Bahia','Paraná'])
