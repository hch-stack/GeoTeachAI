import json,math,unittest
from pathlib import Path
from spatial import fieldwork as f,explore as a
from test_explore29 import run

class Fieldwork(unittest.TestCase):
    def test_plane(self):
        g=dict(x0=-1,y0=-1,width=3,height=3,step=1,values=[0,1,2]*3,nodata=-32768)
        slope,angle=f.gradient(g,0,0)
        self.assertAlmostEqual(slope,math.degrees(math.atan(1/111195.08)),4)
        self.assertEqual(angle,270)
        g['values']=[0]*9
        self.assertEqual(f.gradient(g,0,0),(0,None))
        g['values'][1]=-32768
        self.assertEqual(f.gradient(g,0,0),(None,None))

    def test_segment(self):
        def paths(key):return [[[179.5,0],[-179.5,0]]]
        self.assertAlmostEqual(f.river(paths,'rivers',-179.9,1),111.19508,5)
        self.assertIsNone(f.river(paths,'rivers',0,0))
        self.assertIsNone(f.river(paths,'rivers',180,89))

    def test_station_overlap(self):
        rows=run(layers=['streams','stations'],mode='all',analysis='overlay',km=1,box=[118,21,123,26.5])
        self.assertEqual(sum(r['in_buffer'] for r in rows),13)
        self.assertEqual(len(rows),25)
        self.assertTrue(all(r['river_km']>=0 for r in rows))
        with self.assertRaises(ValueError):run(analysis='overlay')
        with self.assertRaises(ValueError):run(analysis='river',layers=['streams'],km=101)

    def test_archive(self):
        rows=run(layers=['auto'],box=[118,21,123,26.5])
        self.assertEqual(len(rows),485)
        sites=[r for r in rows if r['layer']=='auto']
        self.assertEqual(sum(r['instant_c']!=None for r in sites),457)
        self.assertEqual(sum(r['grid_m']==None for r in sites),4)

    def test_places(self):
        places=json.loads(Path('spatial/places.json').read_bytes())
        self.assertEqual(len(places),650)
        for w,s,e,n in places.values():
            self.assertTrue(-180<=w<=180 and -180<=e<=180 and w!=e and -90<=s<n<=90)
        self.assertIn('臺中市和平區',places)

    def test_virtual_grid(self):
        rows=run(layers=[],analysis='slope',mode='all')
        self.assertEqual(len(rows),108)
        self.assertTrue(any(r['slope_deg']!=None for r in rows))
