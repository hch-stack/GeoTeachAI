import csv
import hashlib
import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring
from test_overlay import scope,read,render

class LocalLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=read('local-layers')
        cls.geo=read('geo/town')
        cls.overlay=dict(read('overlay-tw'),local=cls.pack['areas'])

    def test_origins(self):
        self.assertEqual(set(self.pack['areas']),{r[1] for r in self.geo})
        for key,name in [('overlay','overlay-tw.json'),('town','geo/town.json')]:
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(),self.pack[key])
        for key in ('rail','places'):
            items=[tuple(v) for row in self.pack['areas'].values() for v in row.get(key,[])]
            self.assertCountEqual(items,[tuple(r) for r in self.overlay[key]])
        for _,name,_,parts in self.geo:
            rings=[r for r in parts if all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in r)]
            for key in ('rail','places'):
                for row in self.pack['areas'][name].get(key,[]):
                    self.assertTrue(sum(scope['inside'](*row[-2:],ring) for ring in rings)%2,name)

    def test_every_county(self):
        cfgs=read('api/stat-all')
        data=read('api/C08')
        for county in {r[1][:3] for r in self.geo}:
            layers=sorted({k for n,row in self.pack['areas'].items() if n.startswith(county) for k in row})
            cfg=dict(cfgs['C08-2025-rate-shade-town'],focus=county,layers=layers)
            svg,_,table=json.loads(render(cfg,data,self.geo,cfg['credit'],self.overlay))
            self.assertEqual({r[0] for r in table},{g[1] for g in self.geo if g[1].startswith(county)})
            fromstring(svg)
            count=sum(len(v.get('rail',[])) for n,v in self.pack['areas'].items() if n.startswith(county))
            self.assertEqual(svg.count('<title>臺鐵 '),count)

    def test_one_town_and_wrong_area(self):
        cfg=dict(read('api/stat-all')['C08-2025-rate-shade-臺中市'],focus='臺中市豐原區',layers=['rail'])
        rows=read('api/C08')
        svg,_,table=json.loads(render(cfg,rows,self.geo,cfg['credit'],self.overlay))
        self.assertEqual([r[0] for r in table],['臺中市豐原區'])
        self.assertIn('豐原</title>',svg)
        for change in (dict(focus='新北市'),dict(focus='西區'),dict(layers=['latitude'])):
            with self.assertRaises(ValueError):
                render(dict(cfg,**change),rows,self.geo,cfg['credit'],self.overlay)

    def test_teacher(self):
        cfg=dict(scale='town',mode='percent',unit='%',layers=['rail'])
        shapes=[s for s in self.geo if s[1].startswith('臺中市')]
        def draw(rows):
            return scope['teacher_map'](dict(params=cfg,credit='示例'),[['區','比例']]+rows,shapes,self.overlay)
        rows=[['臺中市西區','25'],['台中市東區','20']]
        self.assertIn('tra-stations',draw(rows))
        for fail in [['臺中市南區','101'],['台中市東區','45'],['南區','0'],['臺中市北區','']]:
            with self.assertRaises(ValueError):draw(rows+[fail])
