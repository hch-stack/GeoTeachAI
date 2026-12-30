import csv
import hashlib
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from studio_tw import SERIES, configurations

ROOT = Path('studio-tw')
AUDIT = json.loads((ROOT / 'evidence.json').read_text())
COUNTIES = [row[1] for row in json.loads(Path('geo/county.json').read_text())]
CARDS = configurations()


class TaiwanCountyMaps(unittest.TestCase):
    def test_counties_and_units(self):
        self.assertEqual(len(set(COUNTIES)), 22)
        self.assertEqual(len(CARDS), 18)
        self.assertEqual(set(CARDS), set(AUDIT['extracts']))
        for card, (cfg,) in CARDS.items():
            dataset, label, unit, _ = SERIES[card[:-4]]
            year = card[-4:]
            self.assertEqual(cfg['year'], year)
            self.assertEqual(cfg['unit'], unit)
            self.assertEqual(cfg['kind'], 'shade')
            self.assertIn(label, cfg['title'])
            self.assertEqual(cfg['source'], 'https://data.gov.tw/dataset/'+str(dataset))
            self.assertIn('政府資料開放授權條款', cfg['credit'])
            evidence = AUDIT['sources'][f'{dataset}-{int(year)-1911}']
            self.assertIn(urlsplit(evidence['url']).hostname, ('www.fia.gov.tw','statis.moi.gov.tw'))
            content = (ROOT / (card+'.json')).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(), AUDIT['extracts'][card])
            rows = json.loads(content)
            self.assertEqual([row[0] for row in rows], COUNTIES)
            for _, period, val in rows:
                self.assertEqual(period, year)
                self.assertIsInstance(val,str)
                self.assertTrue(Decimal(val).is_finite() and Decimal(val)>0)
            if os.environ.get('STUDIO_TW_RAW'):
                self.verify_official(Path(os.environ['STUDIO_TW_RAW']), card, rows, evidence)

    def test_reference_values(self):
        for key, value in {'TWCR2025':'2595.26','TWDR2025':'56.60','TWAI2025':'202.06',
                           'TWIG2023':'1501','TWIT2023':'1165'}.items():
            self.assertIn(['臺北市',key[-4:],value],json.loads((ROOT/(key+'.json')).read_text()))

    def verify_official(self, folder, card, rows, evidence):
        dataset = SERIES[card[:-4]][0]
        roc = int(card[-4:])-1911
        path = folder / f'{dataset}-{roc}.csv'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), evidence['sha256'])
        with path.open(encoding='utf-8-sig',newline='') as f:
            source = csv.reader(f)
            header = next(source)
            table = [row for row in source if row]
        if dataset in (17963,18114):
            self.assertEqual(header[3], '平均數')
            self.assertEqual(table[-1][0],'合計')
            self.assertEqual(sum(int(r[1]) for r in table[:-1]),int(table[-1][1]))
            for row in table[:-1]:
                self.assertLessEqual(abs(Decimal(row[2])/Decimal(row[1])-Decimal(row[3])),Decimal('0.5'))
            pairs = [(r[0],r[3]) for r in table[:-1]]
        else:
            col = header.index({'TWCR':'刑案發生率_件_10萬人口','TWDR':'扶養比','TWAI':'老化指數'}[card[:-4]])
            annual = [r for r in table if r[0] in {f'{roc}年/ {county}' for county in COUNTIES}]
            if dataset==14229:
                for r in annual:
                    self.assertIn([r[0].replace('年/','年 12月/'),*r[1:]],table)
                    self.assertLessEqual(abs(Decimal(r[1])-Decimal(r[2])-Decimal(r[3])),Decimal('.01'))
            pairs = [(r[0].split('/ ')[1],r[col]) for r in annual]
        self.assertCountEqual(pairs,[(county,value) for county,_,value in rows])
