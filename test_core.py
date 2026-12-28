"""Offline release tests, including fallback bytes and machine navigation."""
import unittest
from pathlib import Path
from urllib.parse import urlsplit
import check_core
from core_build import read,base

class CoreRelease(unittest.TestCase):
    def test_backup_and_routes(self):
        check_core.check(False)
    def test_ai_discovery(self):
        def local(url):
            self.assertTrue(url.startswith(base+'core/'))
            return read(url[len(base):])
        seen=set()
        for g in read('core/guide.json')['topics']:
            for theme in local(g['url']):
                manifest=local(theme['url'])
                groups=[manifest] if isinstance(manifest,list) else [local(b['url']) for b in manifest['batches']]
                for batch in groups:
                    for c in batch:
                        self.assertEqual(c['theme'],theme['name'])
                        self.assertNotIn(c['id'],seen)
                        seen.add(c['id'])
                        for field in ('csv','json'):
                            url=urlsplit(c[field])
                            self.assertEqual(url.hostname,'raw.githubusercontent.com')
                            self.assertRegex(url.path,r'^/hch-stack/GeoTeachAI-(Data|Spatial)/[0-9a-f]{40}/')
                        if c['group']=='taiwan':
                            self.assertEqual(c['count'],368)
                            self.assertFalse(set(c['charts']) & {'net_moves','natural_change'})
        self.assertEqual(seen,{r[0] for r in read('core/search.json')})
        self.assertFalse(seen & set(read('api/cards.json')))
        self.assertIn('core/guide.json',Path('read.html').read_text())
