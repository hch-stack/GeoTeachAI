"""Use published URLs, CSV cells and explicit code sets to check the 39 reviewed lessons."""
import csv
import hashlib
import unittest
from collections import Counter
from html import escape
from pathlib import Path

from quality import public
from teaching_guide import SITE, load
from test_find43 import Reader

REVIEWED = set("""
Aa-II-2 Aa-III-2 Af-II-1 Ac-III-2 Ac-III-3 Ac-III-4 Ad-III-1 Ae-III-1 Ae-III-2 Ae-III-3
Af-III-2 Af-III-3 Bc-II-1 Cb-II-1 Cc-II-1 Bc-III-1 Cb-III-1 Cb-III-2 Cc-III-1
地Ab-IV-3 地Ad-IV-3 地Af-IV-4 地Bb-IV-2 地Bd-IV-4 地Bf-IV-2 地Bf-IV-4 地Bg-IV-2 地Bg-IV-4
地Ca-IV-1 地Ca-IV-3 地Cc-V-2 地Ce-V-2 地Cf-V-2 地Ch-V-3 地Ga-V-3 地Ib-V-6 地Ma-V-2 地Mb-V-2 地Mb-V-3
""".split())


def rows(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.reader(stream))


class Lesson46(unittest.TestCase):
    def test_classroom_evidence(self):
        all_rows=load('api/curriculum.json')['items']
        by_code={r['alias']:r for r in all_rows if r['selection'].get('evidence')}
        self.assertEqual(set(by_code), REVIEWED)
        self.assertEqual(Counter(r['selection']['coverage'] for r in by_code.values()),
                         {'可下載試算':13,'須查原站':26})
        extracts=load('lessons/extracts.json')
        used=set()
        curriculum=Path('curriculum.html').read_text()
        for code,row in by_code.items():
            with self.subTest(code=code):
                s=row['selection']
                self.assertTrue(s['references'] and s['needed'] and s['caution'])
                doc=Reader(s['url'].removeprefix(SITE))
                for text in [s['evidence'],s['needed'],s['activity'],s['caution'],row['gap']]:
                    self.assertIn(text,doc.visible)
                self.assertIn(escape(s['evidence']),curriculum)
                self.assertTrue(set(s['references'])<=doc.urls)
                if 'reading' in s:
                    self.assertIn(s['reading']['url'],s['references'])
                    self.assertIn(s['reading']['title'],doc.visible)
                if s['primary'] in extracts:
                    used.add(s['primary'])
                    info=extracts[s['primary']]
                    for url in (SITE+s['primary'],info['license'],SITE+'lessons/extracts.json'):
                        self.assertIn(url,doc.urls)
                elif s['coverage']=='可下載試算':
                    self.assertEqual(code,'地Ab-IV-3')
                    self.assertIn('PH30',s['ids'])
                    self.assertIn('不可用於量距',s['caution'])
                else:
                    self.assertFalse(any(r.get('csv') for r in s['resources']))
        self.assertEqual(used,set(extracts))
        self.assertIn('J0170001',by_code['Ad-III-1']['selection']['reading']['url'])
        self.assertIn('maramataka',by_code['地Ib-V-6']['selection']['reading']['url'])

    def test_attribution(self):
        cards=load('shelf/cards.json')
        metadata=load('lessons/extracts.json')
        self.assertEqual(len(metadata),7)
        for path,info in metadata.items():
            with self.subTest(path=path):
                public(info['source'])
                public(info['license'])
                self.assertTrue(set(info['cards'])<=cards.keys())
                for source in info['inputs']:
                    public(source['source'])
                    self.assertRegex(source['sha256'],r'^[0-9a-f]{64}$')
                self.assertEqual(hashlib.sha256(Path(path).read_bytes()).hexdigest(),info['sha256'])
                header,*records=rows(path)
                self.assertEqual(header[:-5],info["fields"])
                self.assertTrue(info["method"])
                self.assertEqual(len(records),info['rows'])
                for record in records:
                    self.assertEqual(len(header),len(record))
                    self.assertTrue(all(value.strip() and value.lstrip()[0] not in '=+-@' for value in record))
                    self.assertEqual(record[-5:],[info['period'],info['limit'],
                        ' '.join(x['source'] for x in info['inputs']),
                        info['terms']+' '+info['license'],info['credit']])

    def test_examples(self):
        series={r[0]:list(map(int,r[1:3])) for r in rows('lessons/sewage.csv')[1:]}
        self.assertEqual([b-a for a,b in zip(series['113'],series['114'])],[11398,-7784])
        self.assertEqual({r[0]:r[3] for r in rows('lessons/heritage.csv')[1:]},
                         {'1223':'2008','948':'1999','314':'1984','148':'1981','20':'1979'})
        self.assertEqual(rows('lessons/schools.csv')[-1][1:4],['愛群國小','苓雅區、前鎮區','107 學年度'])
        self.assertEqual([r[3] for r in rows('lessons/toilets.csv')[1:]],['00:00-24:00','07:00-21:00'])
        self.assertEqual([r[1] for r in rows('lessons/river.csv')[1:] if r[2]=='田尾鄉'],['全部','部分'])
