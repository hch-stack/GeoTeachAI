import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

class Handoff(unittest.TestCase):
    def test_entry(self):
        self.assertIn('href="handoff.html"',Path('index.html').read_text())
        self.assertIn('handoff.html',Path('sitemap.xml').read_text())
        for source in ['index.json','api/guide.json']:
            self.assertEqual(json.loads(Path(source).read_text())['resources']['start'],
                             'https://hch-stack.github.io/GeoTeachAI/START.md')
        ai=Path('ai.html').read_text()
        for level in '一二三四':
            self.assertIn('第'+level+'層',ai)
        for suffix in ['md','txt']:
            self.assertEqual(Path('GeoTeachAI.'+suffix).read_bytes(),Path('START.md').read_bytes())

    def test_browser_free_example(self):
        cards=json.loads(Path('api/cards.json').read_text())
        lesson=json.loads(Path('api/lessons/G-Ad-IV-2.json').read_text())
        href=cards['C49']['static_map']
        self.assertEqual(next(c for c in lesson['cards'] if c['id']=='C49')['static_map'],href)
        self.assertIn(href,Path('ai.html').read_text())
        labels=[node.text for node in ET.parse('C49.svg').iter('{http://www.w3.org/2000/svg}title')]
        rows=json.loads(Path('api/C49.json').read_text())
        pairs=sorted([(r[0],int(r[3])*100/int(r[2])) for r in rows],key=lambda x:-x[1])
        self.assertEqual(labels,[f'{name} {pct:.2f}%' for name,pct in pairs])
