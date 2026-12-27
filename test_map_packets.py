import json
from pathlib import Path
from functools import lru_cache
import unittest
import chart

BASE = 'https://hch-stack.github.io/GeoTeachAI/'


@lru_cache(None)
def read(url):
    assert url.startswith(BASE)
    return json.loads(Path(url[len(BASE):]).read_text())


class MapPackets(unittest.TestCase):
    def test_packet_parity(self):
        catalog = read(read(BASE+'index.json')['resources']['maps'])['maps']
        routes = {r['url']:r for r in read(BASE+'api/charts.json') if r['geo']}
        self.assertEqual(len(routes),len(catalog))
        self.assertEqual({m['packet'].split('/')[-1] for m in catalog},
                         {f.name for f in Path('api/maps').glob('*.json')})
        for item in catalog:
            with self.subTest(packet=item['packet']):
                p = read(item['packet'])
                route = routes.pop(p['route']['url'])
                self.assertEqual(route,p['route'])
                self.assertEqual(p['count'],len(p['rows']))
                self.assertTrue(all(len(row)==len(p['fields']) for row in p['rows']))
                geo = route['geo']
                self.assertEqual(p['boundary'],BASE+('' if geo=='districts' else 'geo/')+geo+'.json')
                shapes = read(p['boundary'])
                original = read(BASE+'api/'+item['id']+'.json')
                self.assertEqual(chart.render(route,'',shapes,p['rows']),
                                 chart.render(route,'',shapes,original))
        self.assertFalse(routes)
