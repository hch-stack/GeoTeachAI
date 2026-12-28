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
                            folder='spatial' if c['group'] in ('nature','climate','baseline') else 'data'
                            path=Path('library')/folder/c['group']/(c['id']+'.'+field)
                            self.assertEqual(c[field],base+path.as_posix())
                            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),c['sha256'][field])
                        if c['group']=='world':
                            self.assertEqual(c['economies'],base+'library/data/world/economies.json')
                            self.assertTrue(Path('library/data/world/economies.json').is_file())
                        if c['group'] in ('taiwan','annual'):
                            self.assertEqual(c['count'],368)
                            self.assertFalse(set(c['charts']) & {'net_moves','natural_change'})
        self.assertEqual(seen,{r[0] for r in read('core/search.json')})
        self.assertFalse(seen & set(read('api/cards.json')))
        self.assertIn('core/guide.json',Path('read.html').read_text())

    def test_extension_integrity(self):
        from library.data.annual.test_annual import test_annual
        test_annual(None)
        cards={c['id']:c for batch in read('core/index.json')['batches']
               if batch['group'] in ('regions','baseline','climate','annual')
               for c in read(batch['url'][len(base):])}
        for c in cards.values():
            if c['group']=='baseline':
                paired=cards[c['paired_id']]
                self.assertEqual(paired['group'],'climate')
                for a,b in ((c,paired),(paired,c)):
                    self.assertEqual((a['paired_page'],a['paired_json']),(b['page'],b['json']))
                    old,new=[read(item['json'][len(base):]) for item in (a,b)]
                    for key in ('station','lat','lon','fields'):
                        self.assertEqual(old[key],new[key])
                    self.assertEqual([r[0] for r in old['rows']],list(range(1,13)))
                    self.assertTrue(all(27<=r[2]<=30 for r in old['rows']))
            if c['group']=='regions':
                table=read(c['json'][len(base):])
                self.assertEqual([r[0] for r in table['rows']],list(range(1990,2025)))
                self.assertEqual(set(c['charts']),set(table['fields'][1:]))
            if c['group']=='annual':
                self.assertIn('https://data.gov.tw/dataset/77144',c['sources'])
                self.assertEqual(set(c['charts']),{'births','deaths','move_in','move_out'})
