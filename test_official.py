"""Check the downloaded examples without depending on live network in CI."""
from pathlib import Path
from decimal import Decimal
import csv
import hashlib
import json
import os
import unittest
from official import convert as conv

def read(name):
    return json.loads(Path(name+'.json').read_text())

class TestOfficial(unittest.TestCase):
    def test_downloads(self):
        sources=read('official/sources')
        self.assertEqual(set(sources),set(conv.SAMPLES))
        self.assertEqual(conv.COUNTIES,{r[1] for r in read('geo/county')})
        self.assertEqual(conv.WORLD,{r[0] for r in read('geo/world') if len(r[0])==3})
        for key,info in sources.items():
            contents=Path('official/'+key+'.csv').read_bytes()
            self.assertEqual(hashlib.sha256(contents).hexdigest(),info['csv_sha256'])
            header,rows=conv.parse_csv(contents)
            self.assertEqual(header,conv.HEAD)
            self.assertEqual(len(rows),206 if key=='world' else 22)
            self.assertEqual(len(rows),info['rows'])
            self.assertEqual(len(rows),len(set(r[0] for r in rows)))
            self.assertEqual({tuple(r[2:]) for r in rows},{conv.SAMPLES[key][1:]})
            self.assertEqual(info['download'],conv.SAMPLES[key][0])
            self.assertEqual(info['values_sha256'],conv.EXPECTED[key])
            if key=='world':
                reference={code:Decimal(value) for name,code,year,value in read('api/C75') if year=='2022'}
            else:
                reference={name:Decimal(value) for name,year,value in read('studio-tw/'+('TWIG2023' if key=='income' else 'TWCR2025'))}
            self.assertEqual(reference,{r[0]:Decimal(r[1]) for r in rows})
            scope='world' if key=='world' else 'county'
            self.assertEqual(conv.generic(contents,'地區','數值','年份',conv.SAMPLES[key][1:],scope),rows)
            if os.environ.get('RECHECK_GEO_OFFICIAL')=='1':
                self.assertEqual(conv.official(key,conv.download(key)),rows)

    def test_no_unsafe_or_unverified_values(self):
        header='縣市,年,數據\n'
        sample='臺北市,2024,100\n臺北市,2025,22\n高雄市,2025,39\n'
        def check(body=sample,unit='%',kind='百分比',provider='來源',url='https://data.gov.tw/'):
            return conv.generic((header+body).encode(),'縣市','數據','年',['測試','2025',unit,kind,provider,url],'county')
        self.assertEqual([r[:2] for r in check()],[['臺北市','22'],['高雄市','39']])
        for change in ['-1','1e3','150','NaN','Inf','', '數值']:
            with self.assertRaises(ValueError):check(sample.replace('22',change))
        for change in [sample+'臺北市,2025,15\n',sample.replace('高雄市','甲市'),sample.replace('2025','114')]:
            with self.assertRaises(ValueError):check(change)
        for kwargs in [dict(url='http://data.gov.tw'),dict(provider='=1+2'),dict(kind='強度'),dict(unit='人'),dict(kind='總量',unit='人',body=sample.replace('22','-1'))]:
            with self.assertRaises(ValueError):check(**kwargs)
        with self.assertRaises(ValueError):conv.official('taiwan','刑案發生及破獲率,刑案發生率_件_10萬人口\n114年/ 臺北市,10\n114年/ 高雄市,12'.encode())
        with self.assertRaises(ValueError):conv.official('world',b'[{"sourceid":"2","pages":2},[]]')
