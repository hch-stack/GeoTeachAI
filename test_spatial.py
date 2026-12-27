import csv,json,unittest,zipfile
from pathlib import Path
from spatial import analyze as gis
from review_cards import compare,read
from evidence_refresh import match

class Geo(unittest.TestCase):
    def test_bundle(self):
        with zipfile.ZipFile('spatial/bundle.zip') as z:
            for f in ['layers.json','analyze.py','map_layers.py','README.txt']+[r['file'] for r in gis.INDEX.values()]:
                self.assertEqual(z.read(f),Path('spatial',f).read_bytes())
        for k,s in gis.INDEX.items():
            d=gis.load(k)
            self.assertTrue(s['source'] and s['credit'] and s['period'] and s['limit'])
            if 'features' in d:self.assertEqual(len(d['features']),s['count'])
            elif k=='cover':self.assertEqual(len(d),s['count'])
            else:self.assertEqual(sum(map(len,d['rows'])),s['count'])

    def test_quakes(self):
        with open('inquiry/eq24.csv',encoding='utf-8-sig') as f:
            expected={r[0]:float(r[-2]) for r in list(csv.reader(f))[1:]}
        result=list(gis.select('quakes',['plates'],year=2024))
        self.assertEqual(set(expected),{p['id'] for p in result})
        self.assertEqual(sum(p['plates_km']<100 for p in result),72)
        for p in result:self.assertLess(abs(p['plates_km']-expected[p['id']]),.000051)
        subset=list(gis.select('quakes',[],(170,-90,-170,90)))
        self.assertTrue(subset and all(abs(p['lon'])>=170 for p in subset))
        with self.assertRaises(ValueError):list(gis.select('climate',[],year=2024))

    def test_polygon(self):
        poly=[[(0,0),(4,0),(4,4),(0,4),(0,0)],[(1,1),(1,2),(2,2),(2,1),(1,1)]]
        for p,s in [((3,3),'inside'),((1.5,1.5),'outside'),((1,1),'boundary'),((0,3),'boundary')]:
            self.assertEqual(gis.polygon_status(poly,*p),s)
        points=list(gis.select('climate',['tw','basins'],card='CL36'))
        self.assertEqual({p['basins'][0]['name'] for p in points},{'田寮河','保力溪'})
        self.assertIsNone(gis.join(-90,50,['tw'])['tw_m'])
        self.assertEqual(len(list(gis.select('ocean',[],card='ZO01'))),25)
        self.assertEqual(len(list(gis.select('profiles',[],card='ZE01'))),41)

    def test_review_coverage(self):
        cards=read('api/cards.json')
        summary=read('review/index.json')
        self.assertEqual(sum(summary['counts'].values()),len(cards))
        for k,d in cards.items():
            item=read('review/'+k+'.json')
            self.assertEqual(item['sources'],d['links'])
            self.assertTrue(item['next_check'])
            self.assertTrue(set(item['layers'])<=set(gis.INDEX))
            self.assertIn('review/'+k+'.json',Path('cards',k+'.txt').read_text())
        q=read('review/evidence.json')['quakes']
        self.assertEqual(set(q['events']),{p['properties']['id'] for p in gis.load('quakes')['features']})
        self.assertEqual(sum(q['counts'].values()),q['count'])

    def test_no_false_confirmation(self):
        a=dict(indicator='x',definition='registered',unit='people',period='2025',place='A',boundary='v1',method='survey',value=0,origin='ONE')
        for extra,status in [({'unit':'%'},'different_scope'),({'period':None},'missing_metadata'),({'value':None},'missing_value'),({'value':1},'difference_review')]:
            self.assertEqual(compare(a,{**a,**extra})['status'],status)
        self.assertEqual(compare(a,a)['relation'],'shared_origin')
        self.assertEqual(compare(a,{**a,'origin':'TWO'})['relation'],'independence_unconfirmed')
        events=[dict(properties=dict(id=k,utc='2020-01-01T00:00:01+00:00'),geometry=dict(coordinates=[179.9,0])) for k in 'ab']
        self.assertEqual(match(events,{'s':(1577836800,-179.9,0)}),dict(a='ambiguous',b='ambiguous'))
