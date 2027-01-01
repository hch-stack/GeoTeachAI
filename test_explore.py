from pathlib import Path
import unittest
import re
from urllib.parse import unquote,urljoin,urlparse
from html import unescape
import explore as e

class Explore(unittest.TestCase):
    def test_routes(self):
        codes={}
        for p in Path('go').glob('*.json'):
            for key,url in e.read(p).items():
                self.assertTrue(key.startswith(p.stem))
                self.assertEqual(e.key(e.BASE+url),key)
                codes[key]=url
        self.assertEqual(set(codes.values()),{url[len(e.BASE):] for url in e.links()})
        for f in e.OUT.glob('*.html'):
            for link in re.findall('href="([^"]+)"',f.read_text()):
                url=urljoin(e.BASE+str(f),unescape(link))
                if url.startswith(e.BASE):
                    path=unquote(urlparse(url).path.removeprefix('/GeoTeachAI/'))
                    self.assertTrue(Path(path or '.').exists(),url)
                    if path=='go.html':
                        self.assertIn(url.split('=')[-1],codes)
    def test_coverage(self):
        for y in range(2018,2026):
            files=list(e.OUT.glob(f'{y}-*.html'))
            self.assertEqual(len(files),22)
            self.assertEqual(sum(p.read_text().count('<tr><td>') for p in files),368)
        self.assertIn('1000 點',''.join(p.read_text() for p in e.OUT.glob('relief-*.html')))
        self.assertIn('23.91',(e.OUT/'2023-臺北市.html').read_text().split('臺北市信義區</td>')[1].split('</tr>')[0])
        self.assertIn('explore/',Path('index.html').read_text()[:4096])

    def test_fast_paths(self):
        self.assertIn('href="plot-links.html"',Path('index.html').read_text())
        self.assertIn(e.shortcuts(),Path('plot-links.html').read_text())
        years=e.read('explore/world-years.json')
        self.assertIn('2021',years['WB-EG.FEC.RNEW.ZS'])
        registered=set(e.links())
        for k,dates in years.items():
            for year in dates:
                self.assertIn(e.BASE+'core.html?id='+k+'&plot='+year,registered)
        for url in re.findall('href="([^"]+)"',e.shortcuts()):
            if 'plot=' in url:
                self.assertIn(unescape(url),registered)
