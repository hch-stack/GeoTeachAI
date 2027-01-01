"""Follow the homepage as a reader with no script runtime, check against the CSV snapshots."""
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, unquote
import csv
import unittest
from teaching_guide import load,SITE
from test_find43 import Reader

def read(url):
    return Reader(url.removeprefix(SITE))

def table(card):
    with Path(card['csv'].removeprefix(SITE)).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

class Quick46(unittest.TestCase):
    def test_routes(self):
        idx=SITE+'quick/index.json'
        self.assertIn(idx,Reader('index.html').urls)
        self.assertEqual(idx,load('api/guide.json')['resources']['quick_topics'])
        menu=Reader('shelf/find.html').urls
        self.assertIn(SITE+'nature46/',menu)
        for d in load('quick/index.json')['subjects'].values():
            self.assertIn(d['html'],menu)
        visited=set()
        queue=[u for u in menu if u.startswith(SITE+'quick/') and u.endswith('.html')]
        while queue:
            url=queue.pop()
            if url in visited:continue
            visited.add(url)
            doc=read(url)
            self.assertLess(len(doc.visible),4200,url)
            for dest in doc.urls:
                if not dest.startswith(SITE):continue
                path=unquote(urlsplit(dest[len(SITE):]).path)
                self.assertTrue(Path(path or 'index.html').exists(),dest)
                if path.startswith('quick/') and path.endswith('.html'):
                    queue.append(dest)
        self.assertEqual(visited,{SITE+str(p) for p in Path('quick').glob('*.html')})

    def test_world(self):
        ids=set()
        shapes={r[0] for r in load('geo/world.json')}
        for topic in load('quick/world.json'):
            group=load(topic['index'][len(SITE):])
            self.assertEqual(len(group),topic['count'])
            for item in group:
                key=item['id']
                ids.add(key)
                doc=read(item['url'])
                data=load(item['settings'][len(SITE):])
                plots=data['settings']['plots']
                self.assertIn(data['csv'],doc.urls)
                self.assertIn(data['sources'][0],doc.urls)
                menu=load(item["menu"][len(SITE):])
                self.assertTrue(set(plots.values())<=set(menu["routes"].values()))
                self.assertEqual(set(menu["routes"].values()),{u for u in doc.urls if 'core.html?' in u})
                rows=table(data)
                for year in list(rows[0])[1:]:
                    present={r['economy'] for r in rows if r[year]!=''}
                    label=f'{year}｜{len(present)} 個有值'
                    if year in plots:
                        label+=f'，{len(present & shapes)} 個可配對底圖'
                    self.assertIn(label,doc.visible)
                if not menu['routes']:self.assertIn('暫不推薦製圖',doc.visible)
        self.assertEqual(ids,{k for k in load('shelf/cards.json') if k.startswith('WB-')})

    def test_agriculture_climate(self):
        seen=set()
        for name in ['cities','farm']:
            for item in load('quick/'+name+'.json'):
                data=load(item['settings'][len(SITE):])
                doc=read(item['url'])
                seen.add(data['id'])
                self.assertIn(data['csv'],doc.urls)
                self.assertIn(data['quality']['proof']['scope'] if data['quality']['proof'] else data['quality']['label'],doc.visible)
                rows=table(data)
                self.assertEqual({r['url'] for r in data['settings']['charts']},{u for u in doc.urls if '/?id=' in u})
                if name=='cities':
                    self.assertEqual(len(rows),24)
                    for u in data['sources']:
                        self.assertIn(u,doc.urls)
                        q=parse_qs(urlsplit(u).query)
                        self.assertTrue(any(Decimal(r['查詢經度'])==Decimal(q['longitude'][0]) and Decimal(r['查詢緯度'])==Decimal(q['latitude'][0]) for r in rows))
                    for r in rows:
                        self.assertIn(r['月']+r['二公尺均溫攝氏']+r['平均每日降水毫米'],doc.visible)
                else:
                    self.assertIn(data['sources'][0],doc.urls)
                    for col in list(rows[0])[2:4]:
                        best=max(Decimal(r[col]) for r in rows)
                        ties='、'.join(r['行政區'] for r in rows if Decimal(r[col])==best)
                        self.assertIn(ties+' '+format(best,',f'),doc.visible)
        self.assertEqual(seen,{k for k in load('shelf/cards.json') if k.startswith(('CL','FARM'))})
