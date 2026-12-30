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

    def test_supplement_is_not_a_complete_map(self):
        from workshop.routing import supplements
        from workshop.publish import read
        from unicodedata import normalize
        catalog=read('catalog7')['lessons']
        review=read('review7')
        extra=supplements()
        self.assertTrue(extra)
        self.assertEqual(set(extra),{k for k,r in catalog.items() if 'supplement' in r})
        body=Path('curriculum.html').read_text()
        for code,activity in extra.items():
            self.assertEqual(catalog[code]['status'],review[code]['status'])
            self.assertEqual(catalog[code]['status'],'缺圖')
            self.assertFalse(catalog[code]['exercises'])
            self.assertEqual(catalog[code]['supplement'],activity)
            slug=normalize('NFKC',code).replace('地','G-')
            lesson=json.loads(Path('api/lessons',slug+'.json').read_text())
            self.assertEqual(lesson['supplement'],activity)
            self.assertNotIn('map_exercises',lesson)
            level='ⅡⅢⅣⅤ'.index(code.split('-')[1])+2
            page=Path(f'workshop/level-{level}-7.html').read_text()
            block=body.split('id="'+code+'"',1)[1].split('</details>',1)[0]
            for html in (page,block):
                self.assertIn('href="'+escape(activity['url'])+'"',html)
                self.assertIn(escape(activity['note']),html)
