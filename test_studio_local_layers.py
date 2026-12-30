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
        for key in ('rail','places','weather'):
            items=[tuple(v) for row in self.pack['areas'].values() for v in row.get(key,[])]
            self.assertCountEqual(items,[tuple(r) for r in self.overlay[key]])
        for _,name,_,parts in self.geo:
            rings=[r for r in parts if all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in r)]
            for key in ('rail','places','weather'):
                for row in self.pack['areas'][name].get(key,[]):
                    self.assertTrue(sum(scope['inside'](*row[-2:],ring) for ring in rings)%2,name)

    def test_weather_and_local_rivers(self):
        areas=self.pack['areas']
        weather=self.overlay['weather']
        self.assertEqual(len({p[0] for p in weather}),620)
        self.assertEqual(self.overlay['weather_sha256'],read('spatial/weather31')['sha256'])
        self.assertEqual(self.overlay['weather_source'],'https://data.gov.tw/dataset/48901')
        self.assertEqual(sum('weather' in a for a in areas.values()),324)
        self.assertEqual(sum('streams' in a for a in areas.values()),310)
        self.assertEqual(sum(bool(a) for a in areas.values()),356)
        cfg=dict(read('api/stat-all')['C08-2025-rate-shade-county'],layers=['latitude','rivers','rail','places','streams','weather'])
        args=[read('api/C08'),read('geo/county'),cfg['credit']]
        svg,note,_=json.loads(render(cfg,*args,self.overlay))
        self.assertEqual(svg.count('<title>氣象署 '),620)
        self.assertIn('中央氣象署 48901',svg)
        self.assertIn('非即時',note)
        with self.assertRaises(ValueError):render(cfg,*args,dict(self.overlay,weather=weather[:-1]))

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
            cwa=sum(len(v.get('weather',[])) for n,v in self.pack['areas'].items() if n.startswith(county))
            self.assertEqual(svg.count('<title>氣象署 '),cwa)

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
