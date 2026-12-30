import json
import unittest
from pathlib import Path
from xml.etree.ElementTree import fromstring
from studio_surface import configurations, render, grid_for
from print_svg import print_svg

class SurfaceMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards=configurations()
        cls.data={k:json.loads(Path(rows[0]['dataPath']).read_text()) for k,rows in cls.cards.items()}

    def test_local_and_global_maps(self):
        self.assertEqual(sum(map(len,self.cards.values())),36)
        for key,entries in self.cards.items():
            for cfg in entries:
                raw=self.data[key]
                svg,note,table=json.loads(render(cfg,raw,[],None))
                self.assertIn(cfg['title'],''.join(fromstring(svg).itertext()))
                bw=print_svg(svg)
                self.assertIn(cfg['title'],''.join(fromstring(bw).itertext()))
                count=sum(int(v.split()[0]) for _,v in table)
                if key=='SURFACE22':
                    w,s,e,n=cfg['box']
                    expected=(e-w)*(n-s)*16
                else:
                    expected=65311 if key=='SURFACETW' else 14400
                self.assertEqual(count,expected)
                self.assertIn('非行政區統計',note)
                if key=='COVER21':
                    self.assertIn('CC BY 4.0',bw)
                    self.assertIn('ESA WorldCover',bw)
                else:
                    self.assertIn('EGM2008',bw)
                    self.assertIn('0 至 &lt; 200',bw)
                    self.assertIn('≥ 4000',bw)

    def test_georegistration(self):
        cfg=self.cards['SURFACE22'][0]
        grid,extent=grid_for(cfg,self.data['SURFACE22'])
        self.assertEqual(extent,(-180,-90,180,90))
        self.assertEqual((len(grid),len(grid[0])),(720,1440))
        self.assertGreater(grid[int(122*4)][int(266*4)],3500) # 32.125 N, 86.125 E
        self.assertLess(grid[360][120],-1000) # Pacific at 149.875 W
        cfg=self.cards['COVER21'][0]
        grid,(w,s,e,n)=grid_for(cfg,self.data['COVER21'])
        self.assertAlmostEqual(w,120.67)
        self.assertAlmostEqual(n,24.155)
        self.assertEqual(sum(r.count(10) for r in grid),514)

    def test_bad_parameters(self):
        for key,entries in self.cards.items():
            for bad in [dict(layers=['cities']),dict(year='1900'),dict(kind='shade'),dict(signature='')]:
                with self.assertRaises(ValueError):render(dict(entries[0],**bad),self.data[key],[],None)
        with self.assertRaises(ValueError):
            render(dict(self.cards['SURFACE22'][0],box=[0,0,1,1]),self.data['SURFACE22'],[],None)
