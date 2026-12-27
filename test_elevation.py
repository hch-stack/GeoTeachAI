"""Offline tests for NOAA subset generation and response validation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from spatial import elevation as dem


def reply(xs,ys,val=10):
    text = ['Dataset {','} global/ETOPO_2022_v1_60s_N90W180_surface.nc;',
            f'z.z[{len(ys)}][{len(xs)}]']
    text += [f'[{i}], '+', '.join([str(val)]*len(xs)) for i in range(len(ys))]
    text += [f'z.lat[{len(ys)}]',', '.join(str((j+.5)/60-90) for j in ys),
             f'z.lon[{len(xs)}]',', '.join(str((i%21600+.5)/60-180) for i in xs)]
    return '\n'.join(text)


class ElevationTests(unittest.TestCase):
    def test_plan(self):
        data,_,_=dem.plan([-180,-90,180,90])
        self.assertLessEqual(data['width']*data['height'],dem.LIMIT)
        self.assertGreater(data['step_minutes'],1)
        self.assertEqual(len(data['source']),1)
        for v in [(-180,-90),(180,90),(0,0)]:
            data,parts,ys=dem.plan(v*2,point=True)
            self.assertEqual((data['height'],data['width']),(1,1))
            self.assertIn(parts[0][0],range(21600))
            self.assertIn(ys[0],range(10800))

    def test_dateline(self):
        for gap in [1,3,7,10]:
            b=[179.7,0,-179.7,.3]
            info,parts,ys=dem.plan(b,gap)
            self.assertEqual(len(parts),2)
            self.assertEqual(parts[0][-1]+gap,parts[1][0])
            replies={u:reply(xs,ys,-i) for i,(u,xs) in enumerate(zip(info['source'],parts))}
            merged=dem.download(b,gap,fetch=replies.__getitem__)
            self.assertEqual(merged['rows'][0],[0]*len(parts[0])+[-1]*len(parts[1]))
            self.assertTrue(merged['wraps'])

    def test_bad_ranges(self):
        for b in [[0,0,0,3],[180,0,-180,3],[180.1,0,1,1],[0,2,1,-1],
                  [float('nan'),0,30,10],[0,-91,1,1],[1,2]]:
            with self.assertRaises(ValueError):dem.plan(b)
        for step in [0,-2,1,2.3,True]:
            with self.assertRaises(ValueError):dem.plan([-180,-90,180,90],step)

    def test_response(self):
        b=[0,0,0.05,0.01]
        _,parts,ys=dem.plan(b)
        data=reply(parts[0],ys)
        for bad in ['<html/>',data.replace('[0],','[1],'),reply(range(3),ys),
                    reply(parts[0],ys,-99999),reply(parts[0],ys,'Infinity')]:
            with self.assertRaises(ValueError):dem.download(b,fetch=lambda _:bad)
        rec=dem.download(b,fetch=lambda _:data.replace('10, 10, 10','0, -99999, -55'))
        self.assertEqual(rec['rows'],[[0,None,-55]])
        with TemporaryDirectory() as temp:
            f=Path(temp,'grid.json')
            f.write_text(json.dumps(rec))
            self.assertEqual(dem.load_grid(f),rec)
            rec['x0']+=1
            f.write_text(json.dumps(rec))
            with self.assertRaises(ValueError):dem.load_grid(f)
