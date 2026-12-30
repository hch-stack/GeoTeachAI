"""Protect static discovery even for readers that cannot run the interface."""
from html.parser import HTMLParser
from pathlib import Path
import json
import unittest
from urllib.parse import urljoin

ROOT = "https://hch-stack.github.io/GeoTeachAI/"


class Entry(HTMLParser):
    def __init__(self, path, limit=None):
        super().__init__()
        self.links = set()
        self.depth = 0
        self.searches = 0
        self.feed(Path(path).read_bytes()[:limit].decode("utf-8", "ignore"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'details':
            self.depth += 1
        if self.depth:
            return
        if tag in ('a', 'link') and 'href' in attrs:
            self.links.add(urljoin(ROOT, attrs['href']))
        if tag == 'form' and attrs.get('role') == 'search':
            self.searches += 1

    def handle_endtag(self, tag):
        if tag == 'details':
            self.depth -= 1


class TeacherDesign(unittest.TestCase):
    def test_home_without_script(self):
        links = Entry('index.html', 1024).links
        for target in ['official/start.html', 'official/finder.json']:
            self.assertIn(ROOT + target, links)
        self.assertEqual(Entry('index.html', 8192).searches, 1)

    def test_official_entry(self):
        links = Entry('official/start.html').links
        for f in ('finder.json','flow.zip','offline.zip'):
            self.assertIn(ROOT+'official/'+f, links)
        for group in Path('official/groups').glob('*.html'):
            self.assertIn(ROOT+str(group), links)
        for item in json.loads(Path('official/sources.json').read_text()).values():
            self.assertTrue(item['csv'].startswith(ROOT))
            self.assertTrue(Path(item['csv'][len(ROOT):]).is_file())

    def test_short_map_discovery(self):
        start = ROOT + 'maps/'
        self.assertIn(start, Entry('index.html', 2048).links)
        index = Entry('maps/index.html', 4096).links
        short = set()
        for topic in Path('maps/topics').glob('*.html'):
            self.assertIn(ROOT + topic.as_posix(), index)
            self.assertLessEqual(topic.stat().st_size, 4096)
            links = Entry(topic, 4096).links - {ROOT, start}
            self.assertTrue(links)
            self.assertFalse(short & links)
            short.update(links)
        full = {ROOT + p.as_posix() for p in Path('maps').glob('*.html')
                if p.name != 'index.html'}
        self.assertIn(start + 'C49.html', full)
        self.assertEqual(short, full)
