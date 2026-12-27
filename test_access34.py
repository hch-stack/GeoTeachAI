import json,unittest,hashlib
from pathlib import Path
from spatial import zones,grid34
SITE='https://hch-stack.github.io/GeoTeachAI/'
def fetch(record):
    raw=Path(record['url'].removeprefix(SITE)).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==record['sha256']
    return json.loads(raw)

class Access34(unittest.TestCase):
    def test_pages(self):
        index=json.loads(Path('direct/pages.json').read_bytes())
        self.assertEqual(len(index),393)
        for key,item in index.items():
            rows=[]
            for i,link in enumerate(item['pages']):
                page=fetch(link)
                self.assertEqual(page['start'],len(rows)+1)
                self.assertLessEqual(len(page['rows']),40)
                rows.extend(page['rows'])
                self.assertEqual(page['end'],len(rows))
                self.assertEqual(page['next'],item['pages'][i+1]['url'] if i+1<len(item['pages']) else None)
            self.assertEqual(len(rows),item['count'])
            self.assertEqual(rows,json.loads(Path('api/'+key+'.json').read_bytes()))
    def test_shapes(self):
        index=json.loads(Path('direct/wgs.json').read_bytes())
        self.assertEqual(len(index),649)
        for name,r in index.items():
            s=fetch(r)
            self.assertEqual(name,s['name'])
            self.assertEqual(s['rings'],json.loads(json.dumps(zones.rings(name))))
            self.assertEqual(r['points'],sum(map(len,s['rings'])))
    def test_mask_and_width(self):
        hdr=b"{'descr':'|u1','fortran_order':False,'shape':(2,60,60)}"
        head=b'\x93NUMPY\x01\x00'+len(hdr).to_bytes(2,'little')+hdr
        pixels=bytes([10])*3600
        valid=bytes([255])*3599+b'\0'
        d=grid34.render(120.6,23.6,60,head+pixels+valid)
        self.assertEqual((d['valid'],d['missing']),(3599,1))
        for raw in (head+pixels,head+pixels+bytes(3600),head+bytes([11])*3600+valid):
            with self.assertRaises(ValueError):grid34.render(120.6,23.6,60,raw)
        with self.assertRaises(ValueError):grid34.window(120,24,120)
