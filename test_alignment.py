import json,unittest
from pathlib import Path
from html import escape
from workshop.matching import matches
from workshop.edition import edition,base

class Alignment(unittest.TestCase):
    def test_links(self):
        rows=json.loads(Path('curriculum.json').read_text())['items']
        links=matches(rows)
        self.assertEqual(links,json.loads(Path('workshop/lessons-v6.json').read_text()))
        page=Path('curriculum.html').read_text()
        for code,items in links.items():
            block=page.split('id="'+code+'"',1)[1].split('</details>',1)[0]
            for item in items:
                self.assertIn(escape(item['url']),block)
                self.assertIn(escape(item['note']),block)

    def test_compact(self):
        home=Path('index.html').read_text()
        for k,v in edition().items():
            self.assertIn(base+'workshop/'+k,home[:6000])
            self.assertEqual(v,Path('workshop',k).read_text())
            self.assertLess(len(v.encode()),10000)
