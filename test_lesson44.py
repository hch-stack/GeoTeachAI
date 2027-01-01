"""Validate the public lessons as a reader without JavaScript."""
import json
import unittest
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT='https://hch-stack.github.io/GeoTeachAI/'

def read(p):
    return json.loads(Path(p).read_bytes())

class LessonResources(unittest.TestCase):
    def local(self,url):
        self.assertTrue(url.startswith(ROOT),url)
        p=Path(unquote(urlsplit(url[len(ROOT):]).path) or 'index.html')
        self.assertTrue(p.is_file(),url)
        return p

    def test_static_and_api(self):
        links=read('lesson-links.json')
        entries=read('api/lessons.json')['items']
        self.assertEqual(len(links),280)
        self.assertEqual(set(links),{x['code'] for x in entries})
        reverse=defaultdict(list)
        for x in entries:
            code=x['code']
            with self.subTest(code=code):
                cfg=links[code]
                data=read(self.local(x['url']))
                pick=data['selection']
                html=self.local(x['page']).read_text()
                self.assertEqual(pick['url'],x['page'])
                self.assertIn(escape(cfg['activity']),html)
                self.assertIn(escape(data['gap']),html)
                if cfg['category']=='保留':
                    self.assertFalse(pick['primary'])
                if cfg['category']=='補接':
                    self.assertTrue(pick['primary'])
                if pick['primary']:
                    self.assertEqual(pick['primary'],pick['resources'][0]['id'])
                for k in pick['ids']:
                    reverse[k].append(code)
                self.assertEqual(len(pick['resources']),len(set(pick['ids']+cfg['files'])))
                for r in pick['resources']:
                    self.assertTrue(r['quality'] and r['period'])
                    self.assertTrue(r['source'].startswith('https://'))
                    self.assertIn(escape(r['source']),html)
                    for field in ('csv','url','details'):
                        if field in r:
                            self.local(r[field])
                    for field in ('svg','bw'):
                        if 'figure' in r:
                            self.local(r['figure'][field])
                    if 'plot' in r:
                        self.local(r['plot']['url'])
                        self.assertIn(escape(r['plot']['url']),html)
        self.assertEqual(dict(reverse),read('api/by-card.json'))

    def test_examples(self):
        def pick(code):
            return read('api/lessons/'+code+'.json')['selection']
        self.assertEqual(pick('G-Ac-IV-2')['primary'],'inquiry/normal.csv')
        self.assertEqual(pick('G-Ad-IV-4')['primary'],'AGE2025')
        migration=pick('G-Bc-V-2')
        self.assertEqual(migration['primary'],'TWA2025')
        self.assertIn('T36114',migration['ids'])
        self.assertIn('net_moves',migration['resources'][0]['plot']['url'])
        self.assertIn('淨遷移',migration['resources'][0]['plot']['title'])
        terms={v['term']:v for v in read('concepts.json')}
        for term in '全球暖化 沙漠化 缺水 新住民 空氣污染 河階 梅雨 都市更新 貧富差距'.split():
            self.assertTrue(terms[term]['note'] and terms[term]['cards'])
            for k in terms[term]['cards']:
                self.assertTrue(Path('shelf/item',k+'.json').exists())
