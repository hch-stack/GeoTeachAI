import unittest
from collections import Counter
from html import unescape
from pathlib import Path
import re
from quick_maps import ROOT, START, base, read


class QuickMaps(unittest.TestCase):
    def test_static_links(self):
        home = Path('index.html').read_text()
        self.assertIn(START,home[:3000])
        found = Counter()
        pages = list(ROOT.glob('*.html'))
        index = (ROOT/'index.html').read_text()
        for path in pages:
            if path.stem=='index':
                continue
            self.assertIn(base+str(path),home[:24000])
            self.assertIn(base+str(path),index)
            self.assertLess(path.stat().st_size,24000,path)
            html = unescape(path.read_text())
            self.assertNotIn('<script',html)
            self.assertIn('原始來源',html)
            for url in re.findall(r'href="([^"]+)"',html):
                if url.startswith((base+'stats.html?',base+'core.html?')):
                    self.assertIn('>'+url+'</a>',html)
                    found[url]+=1
        expected = [r['url'] for r in read('api/stat-all.json').values()]
        for batch in read('core/index.json')['batches']:
            if batch['group']=='ages':
                for card in read(batch['url'].removeprefix(base)):
                    expected.extend(card['charts'].values())
        self.assertEqual(found,Counter(expected))

    def test_values_and_scope(self):
        for path in ROOT.glob('*.html'):
            if path.stem in ('index','ETOPO'):
                continue
            k,_,county = path.stem.partition('-')
            html = unescape(path.read_text())
            lines = html.split('<pre>')[1].split('</pre>')[0].splitlines()[1:]
            if path.stem=='G-WB5104':
                rows=read('api/G-WB5104.json')
                self.assertEqual(len(rows),180)
                self.assertIn('AG.LND.PRCP.MM',html)
            elif k.startswith('AGE'):
                data = read('library/data/ages/'+k+'.json')
                rows = [[v[f] for f in ('name','population','age0_14','age15_64','age65','senior_pct','dependency_ratio')] for v in data]
            else:
                d=read('api/tables/'+k+'.json')
                self.assertIn(d['source'][0],html)
                rows=[r for r in d['rows'] if r[0].startswith(county)]
            self.assertEqual(lines,['|'.join(map(str,r)) for r in rows],path)
