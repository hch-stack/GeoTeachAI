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
            if info['series'] in ('world','forest','income','taiwan'):self.assertEqual(len(rows),{'world':206,'forest':212,'income':22,'taiwan':22}[info['series']])
            self.assertEqual(len(rows),info['rows'])
            self.assertEqual(len(rows),len(set(r[0] for r in rows)))
            self.assertEqual({tuple(r[2:]) for r in rows},{conv.SAMPLES[key][1:]})
            self.assertEqual(info['download'],conv.SAMPLES[key][0])
            self.assertEqual(info['values_sha256'],conv.EXPECTED[key])
            scope=info['scope']
            local_values={r[0]:Decimal(r[1]) for r in rows}
            if scope=='county':
                source_card=('TWIG' if key.startswith('income') else 'TWCR')+info['year']
                reference={name:Decimal(value) for name,year,value in read('studio-tw/'+source_card)}
                self.assertEqual(reference,local_values)
            elif key=='world':
                self.assertEqual({code:Decimal(value) for _,code,_,value in read('api/C75')},local_values)
            elif info['series']=='forest':
                reference={code:Decimal(value) for _,code,year,value,*rest in read('api/RG15') if year==info['year']}
                self.assertEqual(len(reference),3)
                for code,val in reference.items():self.assertEqual(val,local_values[code])
            digest=hashlib.sha256(json.dumps([r[:2] for r in rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
            self.assertEqual(digest,conv.EXPECTED[key])
            self.assertEqual(conv.generic(contents,'地區','數值','年份',conv.SAMPLES[key][1:],scope),rows)
            if os.environ.get('RECHECK_GEO_OFFICIAL')=='1':
                self.assertEqual(conv.official(key,conv.download(key)),rows)

    def test_comparison_coverage(self):
        sources=read('official/sources')
        self.assertGreaterEqual(len(sources),100)
        self.assertGreaterEqual(len(set(r["download"] for r in sources.values())),100)
        self.assertEqual(sum(r['rows'] for r in sources.values() if r['series'] in ('world','forest','income','taiwan')),1408)
        places={k:{x[0] for x in conv.parse_csv(Path('official/'+k+'.csv').read_bytes())[1]} for k in sources}
        for k,item in sources.items():
            self.assertEqual(set(item['same_indicator']),{a for a,b in sources.items() if a!=k and b['series']==item['series']})
            self.assertEqual(set(item['same_year']),{a for a,b in sources.items() if a!=k and b['year']==item['year'] and b['scope']==item['scope']})
            for other in item['same_indicator']:
                self.assertGreaterEqual(len(places[k]&places[other]),2)
                for label in ('title','unit','kind','agency','source'):self.assertEqual(item[label],sources[other][label])
            for other in item['same_year']:
                self.assertGreaterEqual(len(places[k]&places[other]),2)
                if {item['series'],sources[other]['series']}=={'forest','world'}:self.assertEqual(len(places[k]&places[other]),205)
        for k in ('world2020','forest2021'):
            with self.assertRaises(ValueError):conv.official(k,b'[{"sourceid":"2","pages":1,"page":1,"total":1},[{"indicator":{"id":"AG.LND.ARBL.ZS"},"date":"2022"}]]')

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
