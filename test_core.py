"""Offline release tests, including fallback bytes and machine navigation."""
import unittest
from pathlib import Path
import hashlib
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
                            folder='spatial' if c['group'] in ('nature','climate') else 'data'
                            path=Path('library')/folder/c['group']/(c['id']+'.'+field)
                            self.assertEqual(c[field],base+path.as_posix())
                            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),c['sha256'][field])
                        if c['group']=='world':
                            self.assertEqual(c['economies'],base+'library/data/world/economies.json')
                            self.assertTrue(Path('library/data/world/economies.json').is_file())
                        if c['group']=='taiwan':
                            self.assertEqual(c['count'],368)
                            self.assertFalse(set(c['charts']) & {'net_moves','natural_change'})
        self.assertEqual(seen,{r[0] for r in read('core/search.json')})
        self.assertFalse(seen & set(read('api/cards.json')))
        self.assertIn('core/guide.json',Path('read.html').read_text())
