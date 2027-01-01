"""Offline checks against the published card, map and time-series catalogs."""
import csv
import json
from pathlib import Path
import unittest
from urllib.parse import parse_qs, urlsplit

from related41 import links, SITE


ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class Related41(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = links()
        cls.urls = {r['url'] for group in cls.recs.values() for r in group}
        cls.blocks = {r[0]: r[1] for r in read_json('core/search.json')}

    def test_contract_and_ids(self):
        with (ROOT / 'catalog.csv').open(encoding='utf-8-sig') as f:
            cards = {row['編號'] for row in csv.DictReader(f)}
        self.assertFalse(self.recs.keys() - cards - self.blocks.keys())
        self.assertTrue({k for k in cards if k.startswith('FARM')} <= self.recs.keys())
        for key, group in self.recs.items():
            self.assertTrue(1 <= len(group) <= 4, key)
            self.assertEqual(len(group), len({r['url'] for r in group}), key)
            for r in group:
                self.assertEqual(set(r), {'title', 'url', 'note'})
                self.assertTrue(all(isinstance(v, str) and v.strip() for v in r.values()))
                p = urlsplit(r['url'])
                self.assertEqual(p.scheme, 'https')
                self.assertIn(p.netloc, {'hch-stack.github.io', 'agr.afa.gov.tw', 'api.worldbank.org'})

    def test_published_routes(self):
        maps = read_json('api/stat-all.json')
        for url in self.urls:
            if not url.startswith(SITE):
                continue
            with self.subTest(url=url):
                p = urlsplit(url[len(SITE):])
                q = parse_qs(p.query)
                if p.path == 'stats.html':
                    route = maps[q['map'][0]]
                    self.assertEqual(route['url'], url)
                    self.assertEqual(route['year'], '2025')
                    self.assertEqual(route['unit'], {'area': '公頃', 'yield': '公斤'}[route['metric']])
                    self.assertEqual(route['geo'], {'T': 'town', 'C': 'county'}[route['id'][-1]])
                elif p.path == 'core.html':
                    key = q['id'][0]
                    cards = read_json('core/' + self.blocks[key] + '.json')
                    card = next(c for c in cards if c['id'] == key)
                    self.assertEqual(card['charts'][q['plot'][0]], url)
                else:
                    self.assertTrue(p.path.startswith('tables/'))
                    self.assertIn('<tr>', (ROOT / p.path).read_text(encoding='utf-8'))

    def test_survey_fields_and_period(self):
        reports = read_json('api/crop-audit.json')['reports']
        for key, group in self.recs.items():
            if not key.startswith('FARM'):
                continue
            code = key[4:-1]
            original = group[0]
            report = reports[('C01' if code == 'RICE' else code) + 'county']
            params = parse_qs(urlsplit(original['url']).query, keep_blank_values=True)
            self.assertEqual(original['url'].split('?')[0], report['post'])
            for name in ('crop', 'city', 'item', 'accountingyear'):
                self.assertEqual(params[name], [report['params'][name]])
            if code != 'RICE':
                field = '結實面積' if code in ('601', '602', '620', '621') else '收穫面積'
                self.assertIn(field, original['note'])
                self.assertIn('種植面積', original['note'])
        self.assertTrue(any('crop=102&city=00&isPrint=Y' in u for u in self.urls))
        self.assertEqual({parse_qs(urlsplit(r['url']).query)['accountingyear'][0]
                          for r in self.recs['AG304']}, {'113', '114'})

    def test_population_and_economic_units(self):
        for key in ('REGIND', 'REGCHN', 'WB-SP.POP.TOTL'):
            ref = self.recs[key][0]
            self.assertIn('/IND;CHN/indicator/SP.POP.TOTL?', ref['url'])
            self.assertIn('lastupdated', ref['note'])
            self.assertIn('年中', ref['title'])
        notes = ' '.join(r['note'] for r in self.recs['WB-NY.GDP.PCAP.CD'])
        for unit in ('當年美元', '國際元', '2015 年美元'):
            self.assertIn(unit, notes)
        self.assertIn('每平方公里陸地', self.recs['WB-EN.POP.DNST'][0]['note'])


if __name__ == '__main__':
    unittest.main()
