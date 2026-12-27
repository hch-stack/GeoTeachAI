import unittest,json,zipfile
from pathlib import Path
from spatial.explore import render
class Cross31(unittest.TestCase):
    def run_map(self,layers,**kw):
        q=dict(box=[-180,-90,180,90],mode='all',layers=layers,base='none',km=1,month=9)
        return json.loads(render(json.dumps(dict(q,**kw))))
    def test_sites(self):
        data=self.run_map(['soil','rock','cover'],depth=2)
        self.assertEqual(len(data['rows']),20)
        self.assertTrue(all(r['depth_cm']=='15–30' and r['source_id']==154 and r['old_ma']>=r['young_ma'] and r['cover'] for r in data['rows']))
        self.assertNotIn('unit',self.run_map(['soil'])['rows'][0])
    def test_rain(self):
        zone='淡水河流域'
        data=self.run_map(['rain'],zone=zone)
        self.assertIn('clipPath',data['svg'])
        self.assertEqual(len(data['rows']),38)
        v=[r['monthly_mm'] for r in data['rows'] if r['monthly_mm'] is not None]
        self.assertEqual(len(v),37)
        self.assertEqual(round(sum(v)/len(v),2),json.loads(Path('spatial/areas31.json').read_bytes())['areas'][zone]['rain']['2026-09']['mean_mm'])
        with self.assertRaises(ValueError):self.run_map(['rain'],month=2)
    def test_distribution(self):
        self.assertFalse(Path('spatial/history.json').exists())
        with zipfile.ZipFile('spatial/bundle.zip') as z:
            self.assertNotIn('history.json',z.namelist())
            for key in ['weather31.json','match31.json','zones.json','zones-data.json']:
                self.assertEqual(z.read(key),Path('spatial',key).read_bytes())
