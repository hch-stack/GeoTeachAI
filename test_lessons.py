"""Follow the same public links as a client, using the checked-in Pages tree."""
import csv, hashlib, json, unittest, unicodedata
from decimal import Decimal
from pathlib import Path
from quality import public

ROOT = 'https://hch-stack.github.io/GeoTeachAI/'

def local(url):
    assert url.startswith(ROOT) and '..' not in url
    return Path(url[len(ROOT):])

def read(url):
    return json.loads(local(url).read_text())

class Lessons(unittest.TestCase):
    def setUp(self):
        idx = read(ROOT+'index.json')
        self.lookup = read(idx['resources']['lessons'])['items']
        self.cards = read(ROOT+'api/cards.json')

    def test_all_lessons(self):
        rows = read(ROOT+'api/curriculum.json')['items']
        self.assertEqual(len({r['alias'].lower() for r in self.lookup}),280)
        self.assertEqual(len(self.lookup),len(rows))
        for ref, row in zip(self.lookup,rows):
            self.assertEqual(read(ref['url']),row)
            self.assertEqual(ref['alias'],unicodedata.normalize('NFKC',row['code']))
            self.assertTrue(all(row[key].strip() for key in ['task','gap','method']))
            for link in row['extra']:
                public(link['url'])
            for c in row['cards']:
                k = c['id']
                self.assertEqual(c['sources'], self.cards[k]['links'])
                self.assertTrue(local(c['url']).exists())
                if c['access']=='source':
                    self.assertFalse({'csv','charts'} & c.keys())
                elif c['access']=='csv':
                    self.assertTrue(local(c['csv']).exists())
                    routes = read(c['charts'])
                    self.assertTrue(routes and all(v['params']['id']==k for v in routes))

    def test_evidence(self):
        for k, evidence in read(ROOT+'api/evidence.json').items():
            public(evidence['url'])
            self.assertRegex(evidence['sha256'],r'^[a-f0-9]{64}$')
            p=local(self.cards[k]['csv'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),evidence['csv_sha256'])
            with p.open(encoding='utf-8-sig') as f:
                rows=list(csv.reader(f))
            self.assertEqual(rows[0][:-7],self.cards[k]['fields'])
            self.assertEqual([r[:-7] for r in rows[1:]],read(ROOT+'api/'+k+'.json'))

    def test_teacher_examples(self):
        def lesson(alias):
            return read(next(r['url'] for r in self.lookup if r['alias']==alias))['cards']
        def values(alias,key):
            c=next(c for c in lesson(alias) if c['id']==key)
            with local(c['csv']).open(encoding='utf-8-sig') as f:
                return list(csv.reader(f))[1:]
        self.assertFalse(lesson('Aa-II-1'))
        pops=[next(int(r[1]) for r in values('Ca-II-2',k) if r[0]=='新北市板橋區') for k in ['T36104','T36114']]
        self.assertEqual(pops[1]-pops[0],-4474)
        cities=values('地Ad-IV-2','C49')
        self.assertEqual(len(cities),29)
        self.assertTrue(max(cities,key=lambda r:int(r[3])/int(r[2]))[0].endswith('東勢區'))
        rice=next(r for r in values('地Ae-IV-1','C77') if r[0]=='彰化縣')
        self.assertEqual(round(int(rice[3])*100/int(rice[2]),2),65.74)
        rates={int(r[2]):Decimal(r[3])-Decimal(r[4]) for r in values('地Bc-V-1','RG02')}
        self.assertEqual(min(y for y in rates if rates[y]<0),2022)
        self.assertNotIn(2035,rates)

    def test_classroom_data(self):
        def values(key):
            return read(ROOT+'api/'+key+'.json')
        for k,card in self.cards.items():
            if card.get('evidence',{}).get('kind')=='profile':
                profile=values(k)
                self.assertEqual(len(profile),41)
                dist=[float(row[0]) for row in profile]
                self.assertEqual(dist[0],0)
                self.assertTrue(all(a<b for a,b in zip(dist,dist[1:])))
                for _,height,x,y in profile:
                    self.assertTrue(-11500<float(height)<9000 and abs(float(x))<=180 and abs(float(y))<=90)
        self.assertEqual(len(values('C66')),22)
        for name,arrive,leave,net in values('C66'):
            self.assertEqual(int(arrive)-int(leave),int(net),name)
        self.assertAlmostEqual(sum(float(r[1]) for r in values('C22'))/22,100,places=3)
        self.assertEqual(sum(int(r[3]) for r in values('C06')),1874994)
        for row in read(ROOT+'api/curriculum.json')['items']:
            expected=any(c.get('csv') for c in row['selection']['resources'])
            self.assertEqual(row['status']=='有試算表',expected)
            if row['status']=='到原站查資料':
                self.assertTrue(row['practice'].strip())

    def test_teacher_navigation(self):
        for filename in ('index.html','curriculum.html','data/ZE26.html','topics/taiwan.html'):
            header=Path(filename).read_text().split('</nav>')[0]
            self.assertIn('handoff.html">交給我的 AI',header)
            self.assertIn('https://forms.gle/mjpzQpvxg2ZSvfqYA',header)
