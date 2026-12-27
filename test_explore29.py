from spatial import explore as a
import json,unittest
from pathlib import Path
from xml.etree import ElementTree

def run(**kw):
    q=dict(box=[119,21,123,26],month=7,km=100,mode='ew',base='surface',layers=['stations'])
    q.update(kw)
    result=json.loads(a.render(json.dumps(q)))
    ElementTree.fromstring(result['svg'])
    return result['rows']

class Explore(unittest.TestCase):
    def test_wrapped(self):
        q=dict(base='none',layers=['quakes'])
        crossing=run(box=[160,-32,-160,0],**q)
        both=run(box=[160,-32,180,0],**q)+run(box=[-180,-32,-160,0],**q)
        self.assertEqual({r['id'] for r in crossing},{r['id'] for r in both})
        self.assertEqual(len(crossing),147)
        self.assertEqual(len(run(box=[-180,-90,180,90],**q)),651)

    def test_reject(self):
        for box in [[0,1,0,3],[181,0,30,4],[-5,5,10,5],[180,-5,-180,5]]:
            with self.assertRaises(ValueError):run(box=box)
        with self.assertRaises(ValueError):run(layers=['unknown'])

    def test_terrain(self):
        rows=run()
        self.assertEqual(len(rows),25)
        self.assertEqual(sum(r['group']=='西' for r in rows),12)
        yu=next(r for r in rows if r['name']=='玉山')
        self.assertEqual((yu['station_m'],yu['grid_m']),(3844.8,3751))
        self.assertEqual(next(r['id'] for r in rows if r['name']=='高雄'),'467440')
        self.assertIsNone(a.sample(a.load('surface'),10,10))
        self.assertGreater(a.sample(a.load('relief'),86.93,27.98),5000)
        self.assertEqual(len(a.load('streams')),68641)

    def test_modes(self):
        self.assertEqual(run(box=[10,10,20,20]),[])
        self.assertEqual({r['group'] for r in run(mode='ns')},{'南','北'})
        rows=run(mode='near',km=100)
        self.assertTrue(0<len(rows)<25 and max(r['center_km'] for r in rows)<=100)
        self.assertEqual(len(list(a.points('climate',7))),111)

    def test_paired(self):
        tide,x=json.loads(Path('review/paired.json').read_bytes())
        for data,total in [(tide,240),(x,1436)]:
            self.assertEqual(len(set(t for t,*_ in data['rows'])),total)
            for i in range(2):
                values=[r[i+1] for r in data['rows']]
                self.assertAlmostEqual(max(values)-min(values),data['stats'][i]['span'])
                self.assertEqual(data['rows'][values.index(max(values))][0],data['stats'][i]['utc'])
        self.assertEqual([s['span'] for s in tide['stats']],[2.696,2.475])
        self.assertEqual({s['utc'] for s in x['stats']},{'2024-05-10 06:54'})
