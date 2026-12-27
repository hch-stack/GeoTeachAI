import unittest,json
from pathlib import Path
from spatial import area35 as a,pre35
def fake(w,h,cells,mask=None):
    head=str(dict(descr='|u1',fortran_order=False,shape=(2,h,w))).encode()
    return b'\x93NUMPY\x01\x00'+len(head).to_bytes(2,'little')+head+bytes(cells)+(bytes(mask) if mask is not None else bytes([255])*w*h)
class Land35(unittest.TestCase):
    def test_mask(self):
        p=a.plan([120.5,23.5,120.5+2/12000,23.5+2/12000])
        r=a.compute(p,lambda url:fake(2,2,[10,50,10,50],[255,255,255,0]))['summary']
        self.assertEqual((r['valid'],r['missing']),(3,1))
        self.assertAlmostEqual(r['classes'][0]['percent'],66.667)
        for data in [b'bad',fake(2,2,[0]*4),fake(2,2,[11]*4),fake(1,4,[10]*4)]:
            with self.assertRaises(ValueError):a.compute(p,lambda url:data)
    def test_dateline(self):
        p=a.plan([179.995,1,-179.995,1.01])
        self.assertEqual(len(p['tiles']),2)
        self.assertIn('E177',p['tiles'][0]['url'])
        self.assertIn('W180',p['tiles'][1]['url'])
        self.assertEqual(sum(len(t['indices']) for t in p['tiles']),14400)
    def test_guard(self):
        for b in [[0,1,0,3],[0,5,1,2],[-180,-90,180,90],[0,0,0.000001,1]]:
            with self.assertRaises(ValueError):a.plan(b)
    def test_precomputed(self):
        items=json.loads(Path('spatial/areas35.json').read_bytes())
        for item in items:
            p=a.plan(item['box'],(item['boundary'] or {}).get('title',''))
            self.assertEqual([t['url'] for t in p['tiles']],item['source'])
            self.assertEqual(sum(r['count'] for r in item['classes']),item['valid'])
            self.assertEqual(item['valid']+item['missing'],sum(len(t['indices']) for t in p['tiles']))
        self.assertEqual(items[0]['valid'],11661)
        self.assertEqual(items[-1]['classes'][0]['count'],13530)
    def test_points(self):
        doc=json.loads(Path('spatial/points35.json').read_bytes())
        self.assertEqual(json.loads(json.dumps(list(pre35.records()))),doc['rows'])
        self.assertEqual(pre35.compare(doc['rows']),doc['comparison'])
        self.assertEqual(len(doc['rows']),20)
        self.assertEqual(set(doc['comparison']['excluded']),{'ZS01','ZS31'})
