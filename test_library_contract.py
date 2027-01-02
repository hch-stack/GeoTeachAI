"""Regression checks for the five-layer library and its static metadata."""
import unittest
from pathlib import Path
from teaching_guide import SITE,load
from library_contract import is_rights,upstream

def menu(k):
    return load('quick/draw/'+k+'.json')

class Library(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(menu('C49')['facts']['upstream'],['tw:77132'])
        self.assertEqual(menu('WB-SP.POP.TOTL')['facts']['upstream'],['wdi:SP.POP.TOTL'])
        self.assertEqual(upstream(['https://example.org/indicator/SP.POP.TOTL','https://data.gov.tw.example.org/dataset/77144']),[])
        self.assertTrue(any('gvp_termsofuse' in u for u in menu('G-PL48')['facts']['rights_links']))
        self.assertIn('https://data.gov.tw/license',menu('AGE2025')['facts']['rights_links'])
        self.assertEqual(menu('FARMRICET')['facts']['basis'],'全年作')
        self.assertTrue(is_rights('https://data.gov.tw/license'))
        self.assertIsNone(menu('G-PL48')['facts']['rows'])
        self.assertEqual(upstream(menu('TWA2020')['source_by_slot']['births']),['tw:131138','tw:77140'])
        self.assertEqual(upstream(menu('TWA2020')['source_by_slot']['net_moves']),['tw:77144'])

    def test_vital_sources(self):
        months=menu('TWA2020')['birth_death_months']
        self.assertEqual(months['https://data.gov.tw/dataset/77140'],list(range(1,9)))
        self.assertEqual(months['https://data.gov.tw/dataset/131138'],list(range(9,13)))
        for year in range(2018,2026):
            m=menu('TWA'+str(year))
            self.assertEqual(sorted(sum(m['birth_death_months'].values(),[])),list(range(1,13)))
            self.assertFalse(set(m['birth_death_months']) & set(m['source_by_slot']['net_moves']))
        page=Path('explore/2020-臺中市.html').read_text()
        for label in ('1 至 8 月','9 至 12 月','未核對遷移','臺中市 · '):
            self.assertIn(label,page)
        self.assertIn('長期平均年降水深度（非單年實測）',Path('quick/world.html').read_text())

    def test_scope(self):
        a=menu('AGE2021')['facts']
        self.assertEqual(a['key'],['code','period'])
        self.assertTrue(a['key_unique'])
        self.assertEqual(a['metrics']['senior_pct']['denominator'],'population')
        self.assertEqual(a['metrics']['dependency_ratio']['denominator'],'age15_64')
        self.assertIn('長期平均',menu('WB-AG.LND.PRCP.MM')['facts']['basis'])
        self.assertIn('全年登記',menu('TWA2021')['facts']['basis'])
        for ks,text in [(('C21','C47'),'未列不代表零'),(('C45','C46'),'涵蓋地區'),(('C54',),'0 公頃'),
                        (('C76','C77','T04','T3803'),'重複加總')]:
            for k in ks:self.assertIn(text,menu(k)['restrictions'])
        for path in ('answers/C47.txt','digest/C47.html','data/C47.html','shelf/item/C47.json'):
            self.assertIn('未列所在地',Path(path).read_text())
        self.assertIn('未列所在地',menu('C47')['restrictions'])

    def test_short_guide(self):
        intro=Path('quick/start.txt').read_bytes()[:1024]
        for name in ('local.txt','principles.txt'):
            self.assertIn((SITE+'quick/'+name).encode(),intro)
            self.assertLess(Path('quick',name).stat().st_size,1600)
        rows=Path('quick/local.txt').read_text().splitlines()[1:]
        self.assertEqual(len(rows),8)
        for line in rows:
            year,url=line.split()
            local=Path(url.removeprefix(SITE)).read_text().splitlines()[1:]
            self.assertEqual(len(local),22)
            for row in local:
                city,ref=row.split()
                self.assertEqual(ref,SITE+'explore/'+year+'-'+city+'.html')
                self.assertTrue(Path(ref.removeprefix(SITE)).is_file())
