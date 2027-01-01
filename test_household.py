"""Offline tests for the pinned MOI audit and verification boundaries."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import check_household as hh


def record(year):
    return json.loads(Path(f'guide/registrations-{year}.json').read_bytes())


class HouseholdAudit(unittest.TestCase):
    def test_release_dates_and_counts(self):
        villages = 0
        for year in hh.YEARS:
            proof = record(year)
            approved = hh.reviewed(year,proof)
            self.assertEqual(len(approved),13)
            self.assertIn('未核對遷移',approved[f'TWA{year}'])
            self.assertEqual(set(proof['inputs']),{f'{year-1911}{m:02}' for m in range(1,13)})
            for info in proof['inputs'].values():
                self.assertTrue(info['card'].startswith(f'TWVS{year}'))
                self.assertEqual(info['checks'],736)
                villages += info['rows']
            rows = json.loads(hh.paths(f'TWA{year}')['json'].read_bytes())
            self.assertEqual(proof['totals'],{k:sum(r[k] for r in rows) for k in hh.FIELDS})
        self.assertEqual(villages,744469)
        self.assertEqual(record(2024)['totals'],dict(births=134856,deaths=202107))
        self.assertEqual(record(2023)['totals'],dict(births=135571,deaths=205368))
        self.assertTrue(record(2020)['inputs']['10908']['source'].endswith('/77140'))
        self.assertTrue(record(2020)['inputs']['10909']['source'].endswith('/131138'))

    def test_changed_month_blocks_annual_approval(self):
        for field in ('sha256','url','source','card','checks','hashes'):
            proof = record(2024)
            proof['inputs']['11301'][field] = {'csv':'altered'} if field=='hashes' else 'altered'
            valid = hh.reviewed(2024,proof)
            self.assertNotIn('TWA2024',valid)
            self.assertNotIn('TWVS202401',valid)
            self.assertEqual(len(valid),11)
        proof = record(2024)
        proof['inputs'].pop('11302')
        self.assertFalse(hh.reviewed(2024,proof))

    def test_bad_source_data_rejected(self):
        header = hh.HEADERS['77140']+'\n'
        row = '10908,65000010001,新北市板橋區,留侯里,3,2,1,2,0,2\n'
        codes = {'新北市板橋區':'65000010'}
        for text, error in [(row+row,'重複村里'),(row.replace('3,2,1','3,2,2'),'男女小計'),
                            (row.replace('10908','10909'),'月份'),(row.replace('65000010','65000020'),'鄉鎮代碼'),
                            (row,'覆蓋不足')]:
            with self.assertRaisesRegex(ValueError,error):
                hh.aggregate((header+text).encode(),'77140','10908',codes)
        with self.assertRaisesRegex(ValueError,'欄位改變'):
            hh.aggregate((header+row).encode(),'131138','10908',codes)
        altered = json.loads(Path('guide/months-2024.json').read_bytes())
        altered['11302'] = altered['11301']
        with patch.object(Path,'read_bytes',side_effect=[
                json.dumps(altered).encode(),(hh.ROOT/'taiwan/inputs.json').read_bytes(),
                (hh.ROOT/'taiwan/index.json').read_bytes()]):
            with self.assertRaisesRegex(ValueError,'原表登錄不符'):
                hh.manifest(2024)
