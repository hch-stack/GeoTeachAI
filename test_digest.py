import unittest
from collections import defaultdict
from html import unescape
from pathlib import Path
import re

from digest import ROOT, START, LIMIT, base, read
from text_atlas import RULE


def links(html):
    return [unescape(v) for v in re.findall(r'href="([^"]+)"',html)]


class StaticDigest(unittest.TestCase):
    def test_walk_without_script(self):
        self.assertIn(START,Path('index.html').read_text()[:4096])
        seen=set()
        queue=['index.html']
        while queue:
            name=queue.pop()
            if name in seen:
                continue
            seen.add(name)
            html=(ROOT/name).read_text()
            self.assertLessEqual(len(html.encode()),LIMIT,name)
            self.assertNotIn('<script',html)
            for u in links(html):
                if u.startswith(START):
                    queue.append(u[len(START):] or 'index.html')
                elif u.startswith(base):
                    self.assertTrue(Path(u[len(base):].split('?')[0]).exists(),u)
        self.assertEqual(seen,{p.name for p in ROOT.glob('*.html')})

    def test_every_row_and_route(self):
        charts=defaultdict(set)
        for batch in read('core/index.json')['batches']:
            for card in read(batch['url'].removeprefix(base)):
                charts[card['id']].update(card['charts'].values())
        for v in read('api/tables.json')['tables']:
            k=v['card']
            charts[k].update(r['url'] for r in read('api/tables/'+k+'.json')['routes'])
        for r in read('api/stat-all.json').values():
            if r['id']!='ETOPO':
                charts[r['id']].add(r['url'])
        for k,c in read('answers/cards.json').items():
            rows=[]
            for i in range(1,c['pages']+1):
                s=Path('answers',k+('--'+str(i) if i>1 else '')+'.txt').read_text()
                header,data=s.split(RULE+'\n',1)
                rows.extend(data.splitlines()[1:])
            received=[]
            found=set()
            pages=[ROOT/(k+'.html')]
            for path in pages:
                html=path.read_text()
                for table in re.findall(r'<pre>(.*?)</pre>',html,re.S):
                    received.extend(unescape(table).splitlines()[1:])
                for u in links(html):
                    if u.startswith(START+k+'-p'):
                        next_page=ROOT/u[len(START):]
                        if next_page not in pages: pages.append(next_page)
                    if u.startswith((base+'stats.html?',base+'core.html?',base+'?id=')):
                        found.add(u)
                if not c['rows']:
                    self.assertIn('僅提供來源',html)
                if path==pages[0]:
                    for src in re.findall(r'^來源 (.*)$',header,re.M):
                        self.assertIn(src,links(html),k)
            self.assertEqual(len(received),c['rows'],k)
            self.assertEqual(received,rows,k)
            self.assertEqual(found,charts[k],k)

    def test_scope_choices(self):
        cards=read('core/search.json')
        for k,g in [('lines','profiles'),('relief','nature')]:
            destinations=links((ROOT/(k+'.html')).read_text())
            self.assertEqual({START+r[0]+'.html' for r in cards if r[2]==g},
                             {u for u in destinations if u.startswith(START) and u.endswith('.html')})
        counts={r['url'] for r in read('api/stat-all.json').values()
                if r['id']=='C08' and r['kind']=='symbol' and r['metric']=='age65'
                and r['area'] not in ('county','town')}
        self.assertIn('plot-links.html',links(Path('index.html').read_text()))
        for f in ('plot-links.html','data/C08.html'):
            self.assertTrue(counts.issubset(links(Path(f).read_text())))

    def test_encoded_chat_links(self):
        import shutil
        import subprocess
        if not shutil.which('node'):
            self.skipTest('Node is required for URL parsing tests')
        parser=Path('core.js').read_text().split('const args=chartParams(')[0]
        subprocess.run(['node','-e',parser+"""
const assert=require('node:assert/strict')
const valid='id=REGVNM&plot=SP.URB.TOTL.IN.ZS'
assert.equal(chartParams('?'+valid).toString(),valid)
const encoded='?id=REGVNM%26plot%3DSP.URB.TOTL.IN.ZS'
assert.equal(chartParams(encoded+'&utm_source=chatgpt.com').toString(),valid)
for(const bad of ['&plot=line','&id=REGVNM','&other=1','%26plot%3Dline','%26x%3D1']){
 assert.equal(chartParams(encoded+bad).get('id').includes('&'),true)
}
assert.equal(chartParams('?q=a%26plot%3Db').has('plot'),false)
"""],check=True)
