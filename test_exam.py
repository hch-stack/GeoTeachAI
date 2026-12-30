import json,unittest,re
from pathlib import Path
from workshop.exam import plan,exam_page
from collections import Counter

def read(k):
    return json.loads(Path('workshop',k+'.json').read_text())
banks,courses=read('banks'),read('courses')
maps={k:read(k) for k in 'tw tw_ranges tw_rivers world observations drift water landforms plates'.split()}

def config(c,n,seed):
    return dict(grade=c['grades'][0],course=c['id'],pair=True,style='bw',level='normal',
                counts={k:min(n,len(banks[k]['items'])) for k in c['topics']},seed=str(seed))

class TestExam(unittest.TestCase):
    def test_curriculum(self):
        rows=json.loads(Path('curriculum.json').read_text())['items']
        for c in courses:
            for item in c['related']:
                self.assertTrue(any(all(r[k]==v for k,v in item.items()) for r in rows))
        self.assertEqual(set(banks),set.union(*(set(c['topics']) for c in courses)))
        self.assertIn('exam.txt',Path('workshop/guide.txt').read_text())
        self.assertIn('exam.html',Path('blank.html').read_text())
        for b in banks.values():
            for item in b['items'].values():
                x,y=item['xy']
                self.assertTrue(0<x<1000 and 0<y<(1000 if b['group']=='tw' else 500))
                self.assertTrue(item['source'])
    def test_reject(self):
        cfg=config(courses[0],2,42)
        for change in [dict(grade=7),dict(level='auto'),dict(course='fake'),dict(counts={}),dict(counts={'plates':1}),dict(counts={'plain':4})]:
            with self.assertRaises(ValueError):plan(dict(cfg,**change),courses,banks)
    def test_quotas(self):
        for c in courses:
            for seed in range(60):
                cfg=config(c,seed%6+1,seed)
                pages=plan(cfg,courses,banks)
                self.assertEqual(pages,plan(cfg,courses,banks))
                rows=[r for _,page in pages for r in page]
                self.assertEqual(Counter(r[0] for r in rows),cfg['counts'])
                for group,page in pages:
                    self.assertTrue(1<=len(page)<=6)
                    self.assertTrue(all(banks[k]['group']==group for k,_,_ in page))
                for k,n in cfg['counts'].items():
                    a,b=({r[i] for r in rows if r[0]==k} for i in (1,2))
                    self.assertEqual((len(a),len(b),len(a&b)),(n,n,max(0,2*n-len(banks[k]['items']))))
                    if n==3 and k in ('wind','climate'):
                        for pool in a,b:
                            if k=='wind':self.assertEqual(len(pool&{'sw','winter'}),1)
                            else:self.assertEqual(len({banks[k]['items'][v]['name'] for v in pool}),3)
    def test_print(self):
        for c in courses:
            for level in ('easy','normal','hard'):
                cfg=dict(config(c,3,43),level=level)
                pages=plan(cfg,courses,banks)
                for i,(_,rows) in enumerate(pages):
                    for idx,f in enumerate('AB',1):
                        def draw(mode):return exam_page(cfg,banks,maps,i,f,mode,pages)
                        quiz=draw('quiz')
                        key=draw('key')
                        blank=draw('blank')
                        for r in rows:
                            label='>'+banks[r[0]]['items'][r[idx]]['name']+'<'
                            self.assertIn(label,key)
                            self.assertNotIn(label,quiz)
                            self.assertNotIn(label,blank)
                        self.assertEqual(re.findall('<circle [^>]+>',quiz),re.findall('<circle [^>]+>',key))
                        self.assertEqual('北回歸線' in key or '赤道 0°' in key,level!='hard')
