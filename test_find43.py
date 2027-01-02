"""Follow the same hyperlinks as a script-free reader, including the query."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit, urljoin
from teaching_guide import SITE, load
from routes41 import LABELS, WORLD


class Reader(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.urls, self.visible = set(), ''
        self.page = SITE + path
        self.feed(Path(path).read_text())

    def handle_starttag(self, tag, attrs):
        if tag == 'a' and dict(attrs).get('href'):
            self.urls.add(urljoin(self.page, dict(attrs)['href']))

    def handle_data(self, text):
        self.visible += text


class QuickHTML(unittest.TestCase):
    def test_entry(self):
        entry = SITE+'shelf/find.html'
        self.assertIn(entry.encode(), Path('index.html').read_bytes()[:1200])
        self.assertIn(entry,Reader('index.html').urls)
        todo, seen = {entry}, set()
        while todo:
            url = todo.pop()
            seen.add(url)
            path = url.removeprefix(SITE)
            doc = Reader(path)
            self.assertLess(len(doc.visible),4000,path)
            self.assertNotIn('<script',Path(path).read_text())
            for u in doc.urls:
                if u.startswith(SITE):
                    target = unquote(urlsplit(u.removeprefix(SITE)).path)
                    self.assertTrue(Path(target or 'index.html').exists(),u)
                    if target.startswith('shelf/') and target.endswith('.html') and u not in seen:
                        todo.add(u)
        self.assertEqual(seen,{SITE+str(f) for f in Path('shelf').glob('*.html') if f.name!='index.html'})

    def test_all_local_maps(self):
        counties = {r['name'][:3] for r in load('library/data/annual/TWA2025.json')}
        for year in range(2018,2026):
            page = Reader(f'shelf/local-{year}.html')
            for name in counties:
                path = f'explore/{year}-{name}.html'
                self.assertIn(SITE+path,page.urls)
                doc = Reader(path)
                self.assertTrue(any(u.startswith('https://data.gov.tw/') for u in doc.urls))
                expected = {f'{SITE}core.html?id={prefix}{year}&plot={k}&county={name}'
                            for prefix in ('AGE','TWA')
                            for k in load(f'shelf/item/{prefix}{year}.json')['settings']['plots']}
                self.assertEqual(len(expected),len(LABELS))
                self.assertEqual({u for u in doc.urls if '&county=' in u},expected)

    def test_local_downloads(self):
        for year in range(2018,2026):
            downloads=set()
            for prefix in ('AGE','TWA'):
                key=prefix+str(year)
                url=load(f'quick/draw/{key}.json')['csv']
                self.assertTrue(Path(url.removeprefix(SITE)).is_file())
                self.assertIn(url,Path(f'answers/{key}.txt').read_text())
                downloads.add(url)
            self.assertEqual(len(downloads),2)
            self.assertTrue(downloads<=Reader(f'explore/{year}.html').urls)
            paths=list(Path('explore').glob(f'{year}-*.html'))
            self.assertEqual(len(paths),22)
            for path in paths:
                first=path.read_bytes()[:1024]
                for url in downloads:
                    self.assertIn(url.encode(),first,path)
                self.assertIn(b'plot=senior_pct',first,path)
                self.assertTrue(downloads<=Reader(str(path)).urls)

    def test_blank(self):
        urls = set()
        for path in Path('shelf').glob('blank-*.html'):
            urls.update(Reader(str(path)).urls)
        for row in load('outlines/index.json')['cards'].values():
            if row['kind'] != 'terrain':
                self.assertIn(row['page']+'&title=0&grid=0',urls)
                self.assertIn(row['svg'],urls)
        self.assertIn(SITE+'boundary42/outline.svg',Reader('shelf/blank.html').urls)

    def test_evidence(self):
        world = Reader('shelf/world.html').urls
        for code in WORLD:
            path = Path('shelf/item/WB-'+code+'.json')
            if not path.exists():
                continue
            row = load(str(path))
            plots = row['settings']['plots']
            self.assertIn(SITE+'digest/WB-'+code+'.html',world)
            if plots:
                self.assertIn(plots[max(plots)],world)
                self.assertIn(row['sources'][0],world)
        profiles = Reader('shelf/countries.html').urls
        for key,r in load('shelf/cards.json').items():
            if r['group']=='profiles':
                self.assertIn(SITE+'digest/'+key+'.html',profiles)
        for slug,prefix in [('climate','CL'),('crops','FARM')]:
            doc = Reader('shelf/'+slug+'.html')
            for r in load('stock41/index.json'):
                if r['id'].startswith(prefix):
                    for field in ('svg','bw','url','source'):
                        self.assertIn(r[field],doc.urls)
        for slug,keys in [('farm',('banana','tea','pineapple','peanut')),('regional',('nile','africa','australia','taiwan')),('physical',('andes','plates','contour'))]:
            doc = Reader('shelf/'+slug+'.html')
            for r in load('shelf/alternatives.json')['items']:
                if r['id'] in keys:
                    self.assertIn(r['limit'],doc.visible)
                    self.assertIn(r['url'],doc.urls)
                    for fig in r.get('figures', []):
                        self.assertIn(fig['svg'],doc.urls)
                        self.assertIn(fig['bw'],doc.urls)
