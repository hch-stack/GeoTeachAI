import json,unittest
from spatial import zones as z

class Zones(unittest.TestCase):
    def test_integrity(self):
        bounds=json.loads((z.ROOT/'zones.json').read_bytes())
        self.assertEqual(set(bounds),set(z._data()))
        self.assertEqual(len(bounds),791)
        self.assertNotIn('老梅j溪流域',bounds)
        for name,(w,s,e,n) in bounds.items():
            self.assertTrue(z.source(name)['source'][0].startswith('https://'))
            for path in z.rings(name):
                self.assertEqual(path[0],path[-1])
                self.assertTrue(all((w<=x<=e if w<e else x>=w or x<=e) and s<=y<=n for x,y in path),name)

    def test_clip(self):
        stations=json.loads((z.ROOT/'auto.json').read_bytes())
        for name,count in [('淡水河流域',41),('臺北市',10),('臺中市',37),('臺灣',485)]:
            self.assertEqual(sum(z.classify(name,r['x'],r['y'])=='inside' for r in stations),count)
            self.assertEqual(z.classify(name,*z.rings(name)[0][0]),'boundary')
        self.assertEqual(z.classify('臺北市',121.46,25.20),'outside')
        self.assertEqual(z.classify('日本 Japan JPN',139.75,35.68),'inside')
        self.assertEqual(z.classify('臺灣',118.33,24.45),'inside')
        self.assertRaises(ValueError,z.classify,'未知',0,0)
        self.assertRaises(ValueError,z.classify,'臺灣',181,0)

    def test_means_exclude_missing_and_directions(self):
        rows=[{'layer':'sample','aspect_deg':a,'grid_m':v} for a,v in [(359,0),(1,None),(9,10)]]
        rows.append(dict(layer='stations',grid_m=300))
        self.assertEqual(z.stats(rows)['sample'],dict(count=3,fields={'grid_m':dict(n=2,mean=5)}))
