"""Keep teacher search aligned with the static, script-free card catalog."""
import json
from pathlib import Path
import unittest
from html.parser import HTMLParser


def load(path):
    return json.loads(Path(path).read_bytes())


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.targets = set()
        self.feed(Path(page).read_text())

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.targets.add(dict(attrs).get('href'))


class TeacherSearch(unittest.TestCase):
    def test_home_reader_paths(self):
        base = 'https://hch-stack.github.io/GeoTeachAI/'
        links = Links('index.html').targets
        self.assertTrue({'read.html', 'tables/summary.json', 'tables/index.html',
                         'comparedata/index.html', base+'answers/index.txt'} <= links)
        for topic in load('index.json')['topics']:
            self.assertIn(topic['browse_page'].removeprefix(base), links)

    def test_search_coverage(self):
        extra = load('find-core.json')
        original = set(load('api/cards.json'))
        core = {r[0] for r in extra['rows']}
        self.assertEqual(len(core), len(extra['rows']))
        self.assertTrue(core.isdisjoint(original))
        self.assertEqual(core | original, set(load('answers/cards.json')))
        static = Links('directory.html').targets
        self.assertTrue({f'data/{key}.html' for key in original} <= static)
        self.assertEqual(extra['towns'], [[t['name'],t['code']] for t in load('comparedata/index.json')['towns']])
        self.assertTrue(all(Path('comparedata',code+'.html').is_file() for _,code in extra['towns']))
