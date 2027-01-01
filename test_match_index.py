"""Follow the full static catalogue from the homepage without running JavaScript."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest
import re
from urllib.parse import urljoin
from match_index import load, LIMIT

SITE = 'https://hch-stack.github.io/GeoTeachAI/'


class Directory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.urls = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'details' and (self.depth or dict(attrs).get('id') == 'match'):
            self.depth += 1
        if self.depth and tag == 'a':
            self.urls.append(urljoin(SITE+'match.html',dict(attrs)['href']))

    def handle_endtag(self, tag):
        if self.depth and tag == 'details':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.text.append(data+'\n')


class Matching(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = Directory()
        cls.catalogue.feed(Path('match.html').read_text())
        cls.lines = ''.join(cls.catalogue.text).splitlines()

    def test_links(self):
        self.assertIn('href="match.html"',Path('index.html').read_text())
        self.assertEqual(self.catalogue.depth,0)
        self.assertEqual(Counter(url for url in self.catalogue.urls if '?id=' in url or '?map=' in url),
                         Counter(r['url'] for r in load('api/charts.json')+list(load('api/stat-all.json').values())))
        sources = {k+' '+d['title'] for k,d in load('api/cards.json').items() if d['access']=='source'}
        self.assertTrue(sources.issubset(self.lines),list(sources.difference(self.lines))[:3])

    def test_core(self):
        actual = {}
        for line in self.lines:
            if line.count(' / ') < 3:
                continue
            key,_,rest = line.partition(' / ')
            if not re.fullmatch(r'[a-zA-Z0-9_.-]+',key):
                continue
            self.assertNotIn(key,actual)
            period,plots = rest.rsplit(' / ',2)[-2:]
            actual[key]=(period,{} if plots=='無預設圖' else {
                opt:SITE+'core.html?id='+key+'&plot='+opt for opt in plots.split()})
        for batch in load('core/index.json')['batches']:
            for entry in load(batch['url'].removeprefix(SITE)):
                self.assertEqual(actual.pop(entry['id']), (entry['period'],entry['charts']),entry['id'])
        self.assertFalse(actual)

    def test_small_fallback(self):
        paths = set(Path('match').glob('*.txt'))
        index = Path('match/index.txt')
        paths.remove(index)
        self.assertLessEqual(index.stat().st_size,LIMIT)
        files = {SITE+str(p) for p in paths}
        self.assertEqual(files,{line.split()[-1] for line in index.read_text().splitlines() if line.split()[-1].startswith(SITE+"match/")})
        self.assertTrue(files.issubset(self.catalogue.urls))
        urls=Counter()
        for path in paths:
            self.assertLessEqual(path.stat().st_size,LIMIT)
            urls.update(v for v in path.read_text().split() if v.startswith(SITE))
        for row in load('api/charts.json')+list(load('api/stat-all.json').values()):
            self.assertEqual(urls[row['url']],1,row['url'])
        for batch in load('core/index.json')['batches']:
            for item in load(batch['url'].removeprefix(SITE)):
                self.assertTrue(Path(item['html'].removeprefix(SITE)).is_file())
                for url in item['charts'].values():
                    self.assertEqual(urls[url],1,url)
