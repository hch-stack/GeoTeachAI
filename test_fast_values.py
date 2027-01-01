import json
from pathlib import Path
import unittest

def read(path):
    return json.loads(Path(path).read_bytes())

class FastValues(unittest.TestCase):
    def test_towns(self):
        source = {year:{d['name']:d for d in read(f'library/data/ages/AGE{year}.json')} for year in (2018,2025)}
        seen = set()
        for path in Path('quickdata').glob('tw-*.json'):
            for name,p,a,r,q,b,s,d,n,g,url in read(path)['rows']:
                self.assertNotIn(name,seen)
                seen.add(name)
                for year,values in [(2018,[p,a,r]),(2025,[q,b,s])]:
                    rec = source[year][name]
                    self.assertEqual(values,[rec['population'],rec['age65'],rec['senior_pct']])
                    self.assertTrue(url.endswith('/'+rec['code']+'.html'))
                self.assertLessEqual(abs(d-100*(b/q-a/p)),0.005001)
                self.assertEqual(n,q-p)
                self.assertAlmostEqual(g,100*n/p,delta=0.005001)
        self.assertEqual(seen,set(source[2025]))

    def test_stations(self):
        rows = read('quickdata/rain.json')['rows']
        by_url = {r[5]:r for r in rows}
        self.assertEqual(len(by_url),27)
        for folder in ['weather','weatherplus']:
            for card in read(f'library/spatial/{folder}/index.json'):
                row = by_url[card['source']]
                months = read('library/spatial/'+card['json'])['rows']
                self.assertEqual(row[1:5],[months[m][i] for m in [0,6] for i in [1,5]])
                self.assertTrue(row[-1].endswith(card['id']+'&plot=climate'))

    def test_text_only_charts(self):
        import re
        from html import unescape
        for path in Path('quickdata').glob('*.html'):
            visible = unescape(re.sub('<[^>]*>', ' ', path.read_text()))
            data = read(path.with_suffix('.json'))
            urls = list(data['links'].values())[:2] or [r[-1] for r in data['rows']]
            for url in urls:
                self.assertIn('&plot=',url)
                self.assertIn(url,visible)

    def test_portable(self):
        for p in [Path('read.html'),*Path('quickdata').glob('*')]:
            self.assertLess(p.stat().st_size,32000,p)
            self.assertNotIn('<script',p.read_text())
        self.assertIn('href="observations.html"',Path('index.html').read_text())
        for p in ['read.html','observations.html']:
            text=Path(p).read_text()
            for path in Path('quickdata').glob('*.html'):
                self.assertIn('quickdata/'+path.name,text)
