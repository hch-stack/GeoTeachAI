"""Verify the Taiwan reference layers do not change statistics or silently lose records."""
import json
import unittest
from xml.etree.ElementTree import fromstring
from check_stat_maps import read
from test_overlay import render
from print_svg import print_svg

class TaiwanReference(unittest.TestCase):
    def test_stations(self):
        overlay=read('overlay-tw')
        self.assertEqual(overlay['epsg'],3826)
        rail=overlay['rail']
        self.assertEqual(len(rail),246)
        self.assertEqual([[code,name] for code,name,*_ in rail],[[r[3],r[0]] for r in read('api/T3903')])
        self.assertEqual(rail[0],['0900','基隆',324453,-2780592])
        self.assertEqual(len(overlay['streams']),25)
        self.assertTrue(set(overlay['streams']).isdisjoint(p['name'] for p in read('workshop/nature-sources')['tw_rivers'].values()))
        self.assertIn(overlay['rail_source'],read('api/cards')['T3903']['links'])

    def test_placements(self):
        from test_overlay import scope
        overlay=read('overlay-tw')
        self.assertIn('ne_10m_populated_places',overlay['places_source'])
        self.assertEqual(len({r[0] for r in overlay['places']}),15)
        for ident,name,town,x,y in overlay['places']:
            for geo,expected in [('county',town[:3]),('town',town)]:
                # Match the renderer's even-odd fill rule, including county holes.
                actual=[n for _,n,_,rings in read('geo/'+geo)
                        if sum(scope['inside'](x,y,ring) for ring in rings)%2]
                self.assertEqual(actual,[expected],name)

    def test_output(self):
        for slug in ['C08-2025-rate-shade-county','C08-2025-total-symbol-town','C08-2025-total-dot-county']:
            r=read('api/stat-all')[slug]
            args=[read('api/C08'),read('geo/'+r['geo']),r['credit']]
            _,_,original=json.loads(render(r,*args))
            svg,note,table=json.loads(render(dict(r,layers=['streams','latitude','rail','rivers','places','weather']),*args,read('overlay-tw')))
            self.assertEqual(table,original)
            self.assertEqual(len(fromstring(svg).findall('.//{*}g[@id="tra-stations"]/{*}rect')),246)
            self.assertEqual(svg.count('<title>城鎮 '),15)
            self.assertIn('站點，非路線',note)
            self.assertIn('非完整河網',note)
            self.assertIn('原表未列觀測日',svg)
            if r['kind']=='shade':
                mono=print_svg(svg)
                self.assertEqual(mono.count('<title>臺鐵 '),246)
                self.assertEqual(mono.count('<title>氣象署 '),620)
                self.assertIn('國營臺灣鐵路股份有限公司 33425',mono)
                self.assertIn('經濟部水利署 RIVERLIN',mono)

    def test_wrong_layers(self):
        r=read('api/stat-all')['C08-2025-rate-shade-county']
        args=[read('api/C08'),read('geo/county'),r['credit']]
        overlay=read('overlay-tw')
        for key in ('rail','streams','places','weather'):
            with self.assertRaises(ValueError):render(dict(r,layers=[key]),*args,dict(overlay,**{key:[]}))
            with self.assertRaises(ValueError):render(dict(r,layers=[key]),*args,read('overlay-world'))
