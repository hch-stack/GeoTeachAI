import re
import unittest
from pathlib import Path
from text_atlas import ROOT, URL, LIMIT, base, read, clean
from plain_tables import content

class TextAtlas(unittest.TestCase):
    def test_walk(self):
        for f in ['index.html','read.html','llms.txt','START.md']:
            self.assertIn(URL+'index.txt',Path(f).read_text())
        seen=set()
        todo=['index.txt']
        while todo:
            f=todo.pop()
            if f in seen:continue
            seen.add(f)
            data=(ROOT/f).read_bytes()
            self.assertLessEqual(len(data),LIMIT,f)
            todo.extend(re.findall(re.escape(URL)+r'([\w.\-]+\.txt)',data.decode()))
        self.assertEqual(seen,{p.name for p in ROOT.glob('*.txt')})

    def test_numeric_editions(self):
        registry=read(ROOT/'cards.json')
        self.assertEqual(set(registry),set(read('tables/cards.json')))
        def check(k,rows,links,world=False):
            rec=registry[k]
            self.assertEqual(rec['rows'],len(rows),k)
            chunks=[(ROOT/(k+('--'+str(i) if i>1 else '')+'.txt')).read_text()
                    for i in range(1,rec['pages']+1)]
            if not rows:
                self.assertIn('來源指引',chunks[0])
            else:
                expected=['\t'.join(map(clean,row)) for row in rows]
                received=[]
                for chunk in chunks:
                    tail=chunk.split('圖表請複製符合條件的完整網址。\n',1)[1].splitlines()
                    if len(chunks)>1:
                        self.assertTrue(chunk.startswith('第 '))
                        self.assertIn('本頁',chunk.splitlines()[0])
                    received.extend(line.split('\t',1)[1] if world else line for line in tail[1:])
                self.assertEqual(received,expected,k)
            text=chunks[0]
            if '所有製圖網址 ' in text:
                text+=''.join(p.read_text() for p in ROOT.glob('plots-'+k+'*.txt'))
            for u in links:self.assertIn(u,text,k)
        for batch in read('core/index.json')['batches']:
            for c in read(batch['url'].removeprefix(base)):
                rows=c['comparison']['rows'] if c.get('comparison') else content(c,read(c['json'].removeprefix(base)))[1]
                check(c['id'],rows,[*c['charts'].values(),c['source']],c['group']=='world')
        ids={t['card'] for t in read('api/tables.json')['tables']}
        for k,c in read('api/cards.json').items():
            d=read('api/tables/'+k+'.json') if k in ids else {}
            if k=='G-WB5104':d['rows']=read('api/G-WB5104.json')
            check(k,d.get('rows',[]),[*c['links'],*[r['url'] for r in d.get('routes',[])]])
