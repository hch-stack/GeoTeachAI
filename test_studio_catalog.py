"""Ensure the AI index never offers a link or overlay outside the renderer's allowlist."""
import unittest
from urllib.parse import urlsplit, parse_qs
from studio_catalog import read, OUT, SITE, ROOT

class StudioCatalogTests(unittest.TestCase):
    def test_coverage(self):
        cards, catalog = read('api/cards'),read('studio/catalog')
        self.assertEqual(set(cards),set(catalog))
        mapped = {r['id'] for r in read('api/stat-all').values()}-{'ETOPO'}
        for k,r in catalog.items():
            self.assertEqual(r['sources'],cards[k]['links'])
            self.assertEqual(r['status'],'map' if k in mapped else cards[k]['access'])
            self.assertEqual(r['maps'],ROOT+k+'.html' if k in mapped else None)
            if k in mapped:
                self.assertTrue((OUT/(k+'.html')).is_file())
        for page in OUT.glob('*.html'):
            self.assertLess(page.stat().st_size,24000,page)
    def test_urls_and_layers(self):
        maps, stats=read('studio/maps'),read('api/stat-all')
        self.assertEqual(set(maps),set(stats))
        for slug,r in maps.items():
            cfg=stats[slug]
            self.assertEqual(r['url'].split('?')[0],SITE+'studio.html')
            self.assertEqual(parse_qs(urlsplit(r['url']).query),{'map':[slug]})
            for key in ('id','year','title','unit'):
                self.assertEqual(r[key],cfg[key])
            if cfg.get('geo')=='world':
                self.assertEqual(set(r['layers']),{'rivers','latitude','cities'})
            elif cfg.get('county') or cfg['kind']=='contour':
                self.assertEqual(r['layers'],[])
            else:
                self.assertEqual(set(r['layers']),{'rivers','latitude'})
            for key in ('overlay','data','boundary'):
                if r[key]:
                    self.assertTrue((OUT.parent/r[key].removeprefix(SITE)).is_file(),slug)
