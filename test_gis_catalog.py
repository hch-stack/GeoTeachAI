import csv
import hashlib
import json
import unittest
from pathlib import Path
from gis_catalog import SITE,locations


class Catalog(unittest.TestCase):
    def test_links(self):
        data=json.loads(Path('gis/index.json').read_text())
        self.assertEqual(data['order'],['longitude','latitude'])
        start=Path('gis/start.txt').read_text()
        self.assertLess(len(start.encode()),4096)
        self.assertIn(SITE+'gis/index.html',Path('index.html').read_bytes()[:2048].decode('utf8','ignore'))
        for r in [*data['layers'].values(),*data['additional_geojson'].values()]:
            self.assertIn(r['url'],start)
            raw=Path(r['url'].removeprefix(SITE)).read_bytes()
            if 'features' in r:
                self.assertEqual(hashlib.sha256(raw).hexdigest(),r['sha256'])
                self.assertEqual(len(json.loads(raw)['features']),r['features'])

    def test_stations(self):
        with open('gis/stations.csv',encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))[1:]
        self.assertEqual(rows,[list(map(str,r)) for r in locations()])
        self.assertEqual(len({r[0] for r in rows}),620)
        self.assertTrue(all(r[-1] for r in rows))
        self.assertIn(['466910','鞍部','121.529731','25.182586','63000120','臺北市北投區'],rows)
        self.assertIn('高齡占比相差10.08個百分點',Path('maps/C08-宜蘭縣.html').read_text())
