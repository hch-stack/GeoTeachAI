import csv
import json
import unittest
from collections import Counter
from pathlib import Path

root=Path('inquiry')

def rows(key):
    with (root/(key+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))[1:]

class Inquiry(unittest.TestCase):
    def test_catalog(self):
        entries=json.loads((root/'index.json').read_text())
        self.assertEqual(len(entries),20)
        self.assertIn('/inquiry/guide.txt',Path('ready.txt').read_text())
        for i,d in enumerate(entries,1):
            text=(root/f'{i}.txt').read_text()
            for k in ('method','finding','check','terms'):
                self.assertIn(d[k],text)
            for u in d['files']:
                self.assertTrue(u.startswith('https://hch-stack.github.io/GeoTeachAI/inquiry/'))
                self.assertGreater((root/u.split('/')[-1]).stat().st_size,100)
            self.assertGreaterEqual(len(set(d['sources'])),2)

    def test_fields(self):
        total=Counter()
        for y,c,n,area,v in rows('town'):
            total[y,c,n[:3]]+=int(v)
        mango=Counter()
        for y,c,n,area,v,delta in rows('county'):
            self.assertEqual(int(v)-total.pop((y,c,n)),int(delta))
            self.assertLessEqual(abs(int(delta)),3)
            if n=='臺南市' and '芒果' in c:mango[y]+=int(v)
        self.assertFalse(total)
        self.assertEqual([mango[str(y)] for y in range(2021,2026)],[82761171,45544906,87926997,61914224,43981459])
        for y,c,_,__,co,town in rows('audit'):
            for name,expected in [('county',co),('town',town)]:
                self.assertEqual(sum(int(r[4]) for r in rows(name) if r[:2]==[y,c]),int(expected))

    def test_stations(self):
        normal=rows('normal')
        self.assertEqual(len(set((r[0],r[1]) for r in normal)),100)
        for station,days in [('基隆',57),('高雄',9.2)]:
            r=next(r for r in normal if r[:3]==[station,'雨日_天','1991~2020'])
            self.assertAlmostEqual(sum(float(r[i]) for i in [3,4,14]),days)
        for station in ['澎湖','臺北']:
            yr,*months=[r for r in rows('wind') if r[0]==station]
            self.assertEqual(len(months),12)
            self.assertEqual(sum(int(r[2]) for r in months),2707)
            for r in [yr]+months:self.assertEqual(sum(map(int,r[4:])),int(r[2]))
            for i in range(4,13):self.assertEqual(sum(int(r[i]) for r in months),int(yr[i]))

    def test_spatial(self):
        for key,n,hits in [('eq24',99,72),('usgs',4,4)]:
            rr=rows(key)
            self.assertEqual(len(set(r[0] for r in rr)),n)
            self.assertEqual(sum(float(r[-2])<100 for r in rr),hits)
            for r in rr:self.assertEqual(float(r[-2])<100,bool(int(r[-1])))
        for col in [4,5]:
            self.assertEqual({r[1] for r in rows('capital') if float(r[col])>2000},{'Sucre','La Paz','Quito','Bogota'})
