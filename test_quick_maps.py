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
        self.assertIn('href="plot-links.html"',home)
        shortcuts = Path('plot-links.html').read_text()
        found = Counter()
        pages = list(ROOT.glob('*.html'))
        index = (ROOT/'index.html').read_text()
        for path in pages:
            if path.stem=='index':
                continue
            self.assertIn(base+str(path),shortcuts[:24000])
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

    def test_short_counties_and_direct_sources(self):
        from official.intent import resolve
        from urllib.parse import unquote
        maps = read('api/stat-all.json')
        raw = read('official/groups/twlocalpop.json')['2025']['download']
        local = list(ROOT.glob('C08-*.html'))
        self.assertEqual(len(local), 22)
        for p in local:
            county = p.stem[4:]
            head = p.read_bytes()[:4096].decode('utf8','ignore')
            self.assertIn('</pre>',head)
            self.assertIn(raw,head)
            for question,code in [('總人口','total-symbol'),('高齡人口數','age65-symbol'),('65歲以上人口比例','rate-shade')]:
                r = resolve('2025年底'+county+question,{})
                self.assertFalse(r['verified'])
                self.assertEqual(r['action'],'browser')
                self.assertEqual(unquote(r['data']),base+p.as_posix())
                self.assertEqual(r['map'],maps['C08-2025-'+code+'-'+county]['url'])
                self.assertIn(r['map'],head)
        for q in ['2024年新竹市總人口','2025年1月宜蘭縣高齡人口數','2025年底嘉義高齡人口比例',
                  '2025年底花蓮縣總人口和高齡人口','2025年底宜蘭縣總人口加河川','2025年底雲林縣各區總人口']:
            self.assertEqual(resolve(q,{'series':[]})['action'],'clarify')
        for k in ('C02','C29','C75','D117'):
            table = read('api/tables/'+k+'.json')
            self.assertIn('https://api.worldbank.org/v2/country/all/indicator/'+table['source'][0].split('/')[-1]+'?date='+table['rows'][0][2],(ROOT/(k+'.html')).read_text())
