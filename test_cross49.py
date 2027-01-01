"""Offline checks only. No official download in the test suite."""
import gzip
import json
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import cross49 as cross


class CrossSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(cross, 'urlopen', side_effect=AssertionError('offline')):
            cls.data = cross.load()
        cls.cards = cls.data['cards']

    def test_scope(self):
        self.assertEqual(self.data['independent_confirmed'], 0)
        self.assertEqual(len(self.data['sources']), 6)
        self.assertEqual(len(self.cards), 8)
        self.assertEqual({c['topic'] for c in self.cards.values()}, {'人口', '農業', '能源', '環境'})
        rows = [(c, r) for c in self.cards.values() for r in c['rows']]
        self.assertEqual(len({r['economy'] for c, r in rows}), 14)
        self.assertEqual(Counter(r['status'] for c, r in rows),
                         dict(equal=25, different=182, incompatible=5, wdi_blank=1))
        for card, row in rows:
            if row['status'] == 'equal':
                self.assertEqual(card['lineage'], '可能同源')
            if row['status'] in {'wdi_blank', 'incompatible'}:
                self.assertIsNone(row['delta'])
            else:
                self.assertEqual(Decimal(row['external'])-Decimal(row['wdi']), Decimal(row['delta']))

    def test_units_and_missing(self):
        def point(code, iso, year):
            return next(r for r in self.cards['WB-'+code]['rows']
                        if r['economy'] == iso and r['year'] == year)
        missing = point('EG.ELC.NUCL.ZS', 'DEU', '2024')
        self.assertIsNone(missing['wdi'])
        self.assertEqual(Decimal(missing['external']), 0)
        self.assertEqual(point('EG.ELC.NGAS.ZS', 'USA', '2023')['status'], 'incompatible')
        self.assertEqual(point('SP.POP.TOTL', 'USA', '2023')['wdi'], '336755052')
        self.assertEqual(Decimal(point('AG.PRD.CREL.MT', 'FRA', '2023')['external']), 64252500)
        self.assertEqual(point('EN.GHG.CO2.MT.CE.AR5', 'FRA', '2023')['delta'], '-5.13893')
        self.assertEqual(cross.normalize('share', ['1', '2', '4']), 75)
        for invalid in (['1', '0'], ['2', '1'], ['NaN', '5'], ['-1', '1']):
            with self.assertRaises(ValueError):
                cross.normalize('share', invalid)

    def test_source_dimensions(self):
        head = 'freq,unit,airpol,src_crf,geo\\TIME_PERIOD\t2023 \n'
        line = 'A,THS_T,CO2,TOTX4_MEMO,FR\t279015.17 \n'
        with patch.object(cross, 'sample', return_value=[('FRA', '2023')]):
            def extract(body):
                return cross.extract('env_air_gge', gzip.compress((head+body).encode()))
            self.assertEqual(list(extract(line).values()), ['279015.17'])
            for wrong in (line*2, line.replace('THS_T', 'MIO_T'), line.replace('CO2', 'GHG'),
                          line.replace('279015.17', ':'), line.replace('279015.17', '1 p')):
                with self.assertRaises(ValueError):
                    extract(wrong)

    def test_national_population_and_exposure(self):
        with patch.object(cross, 'sample', return_value=[('USA', '2023')]):
            ages = 'SEX,AGE,POPESTIMATE2023\n'+''.join(f'0,{i},1\n' for i in range(101))
            with self.assertRaises(ValueError):
                cross.extract('census', (ages+'0,999,100\n').encode())
            self.assertEqual(cross.extract('census', (ages+'0,999,101\n').encode())['USA','2023','999'], '101')
            country = dict(IndicatorCode='SDGPM25', SpatialDimType='COUNTRY', SpatialDim='USA',
                           TimeDimType='YEAR', TimeDim=2023, Dim1Type='RESIDENCEAREATYPE',
                           Dim1='RESIDENCEAREATYPE_TOTL', Dim2=None, Dim3=None, NumericValue=9.83)
            urban = dict(country, Dim1='RESIDENCEAREATYPE_URB', NumericValue=12)
            both = json.dumps(dict(value=[country, urban])).encode()
            self.assertEqual(list(cross.extract('who', both).values()), ['9.83'])

    def test_archive_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory, 'tamper.json')
            for field, value in [('delta', '1'), ('inputs', ['0']), ('wdi', None)]:
                copy = json.loads(cross.AUDIT.read_text())
                copy['cards']['WB-SP.POP.TOTL']['rows'][0][field] = value
                temp.write_text(json.dumps(copy))
                with self.assertRaises(ValueError):
                    cross.load(temp)
