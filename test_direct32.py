import unittest,json,hashlib
from pathlib import Path
from direct import read
from spatial.compare32 import compare
class Access(unittest.TestCase):
    def test_tables(self):
        d=json.loads(Path('direct/index.json').read_bytes())
        self.assertEqual(sum(bool(c['rows']) for c in d['cards'].values()),393)
        for k,c in d['cards'].items():
            if c['rows']:self.assertEqual(read.read(k)['rows'],json.loads(Path('api/ready/'+k+'.json').read_bytes())['rows'])
    def test_all_shapes(self):
        for g in ('world','districts','county','town'):
            original=json.loads(Path('districts.json' if g=='districts' else 'geo/'+g+'.json').read_bytes())
            index=json.loads(Path('direct/'+g+'.json').read_bytes())['items']
            self.assertEqual(len(index),len(original))
            if g!='districts':original={r[0]:r for r in original}
            for key,(_,stem,n,sha) in index.items():
                raw=b''.join(Path(f'direct/{g}/{stem}-{i}.txt').read_bytes() for i in range(1,n+1))
                self.assertEqual(hashlib.sha256(raw).hexdigest(),sha)
                self.assertEqual(json.loads(raw),original[key])
        with self.assertRaises(ValueError):read.read('C49','world','BRA')
    def test_years(self):
        a=compare('臺中市','臺北市','rain')
        self.assertEqual(a['years'],['2023','2024'])
        self.assertEqual(a['rows'][0]['used'],25)
        self.assertEqual(a['rows'][1]['values'],[1624.65,2438.15])
        with self.assertRaises(ValueError):compare('臺中市','臺北市','wind')
        with self.assertRaises(ValueError):compare('臺中市','日本 Japan JPN','quakes')
        self.assertEqual(compare('臺中市','臺北市','rain',9)['rows'][0]['values'],[None]*3)
    def test_shards(self):
        full=json.loads(Path('spatial/month32.json').read_bytes())['sites']
        parts=[s for path in Path('spatial/monthly').glob('*.json') for s in json.loads(path.read_bytes())['sites']]
        self.assertEqual(sorted(parts,key=lambda s:s['id']),sorted(full,key=lambda s:s['id']))
        self.assertEqual(len(set(s['id'] for s in full)),451)
    def test_cover(self):
        from spatial.compare32 import cover_url,cover_result
        u=cover_url(120.6,23.6)
        self.assertIn('N21E120',u)
        self.assertIn('S24W048',cover_url(-46.6,-23.5))
        d=dict(coordinates=[120.6,23.6],values=[10.0],band_names=['map_b1'])
        self.assertEqual(cover_result(120.6,23.6,u,d)['label'],'樹木')
        for bad in [dict(values=[0]),dict(values=[None]),dict(values=[10.1]),dict(coordinates=[23.6,120.6]),dict(band_names=['quality'])]:
            with self.assertRaises(ValueError):cover_result(120.6,23.6,u,dict(d,**bad))
