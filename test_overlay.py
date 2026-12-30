"""Projection, source selection and print regression tests, no runtime GIS dependencies."""
from itertools import combinations
import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring

import chart
from check_stat_maps import read
from print_svg import print_svg

scope=vars(chart).copy()
exec(Path('stat_plot.py').read_text(),scope)
render=scope['stat_render']

class OverlayTests(unittest.TestCase):
    def test_every_extent_kind_and_subset(self):
        seen=set()
        for cfg in read('api/stat-all').values():
            if not cfg.get('geo') or cfg.get('county'):continue
            group=cfg['area'],cfg['kind']
            if group in seen:continue
            seen.add(group)
            world=cfg['geo']=='world'
            geo=read('geo/'+cfg['geo'])
            if cfg.get('region'):geo=[g for g in geo if read('geo/continents').get(g[0])==cfg['region']]
            data=read('api/'+cfg['id'])
            pack=read('overlay-world' if world else 'overlay-tw')
            choices=['latitude','rivers']+(['cities'] if world else [])
            original,_,table=json.loads(render(cfg,data,geo,cfg['credit']))
            for n in range(1,len(choices)+1):
                for picked in combinations(choices,n):
                    with self.subTest(group=group,layers=picked):
                        image,note,rows=json.loads(render(dict(cfg,layers=list(picked)),data,geo,cfg['credit'],pack))
                        self.assertEqual(rows,table)
                        self.assertNotEqual(original,image)
                        self.assertEqual('虛線為' in note,'latitude' in picked)
                        self.assertEqual('白邊實線為' in note,'rivers' in picked)
                        self.assertEqual('圓點為' in note,'cities' in picked)
                        self.assertTrue(fromstring(image).tag.endswith('svg'))
                        if n==len(choices) and group in [('asia','shade'),('county','shade')]:
                            bw=print_svg(image)
                            self.assertTrue(fromstring(bw).tag.endswith('svg'))
                            self.assertIn('stroke-dasharray="8 5"',bw)
                            if cfg['area']=='asia':
                                self.assertIn('臺北（定位用）',image)
                                self.assertNotIn('紐約（定位用）',image)
        self.assertEqual(len(seen),13)

    def test_block_incompatible(self):
        paths=scope['overlay_paths']
        for geo,pack,layers,county in [('town','tw',['cities'],None),('world','tw',['rivers'],None),
            ('county','world',['rivers'],None),('town','tw',['latitude'],'臺中市'),
            ('world','world',['latitude','latitude'],None),('world','world',['bogus'],None)]:
            cfg=dict(geo=geo,kind='shade',layers=layers,county=county)
            with self.assertRaises(ValueError):paths(cfg,[],read('overlay-'+pack))
