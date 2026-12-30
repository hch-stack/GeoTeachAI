import json,unittest,re
from pathlib import Path
from workshop.exam import plan,exam_page
from collections import Counter

def read(k):
    return json.loads(Path('workshop',k+'.json').read_text())
banks,courses={**read('banks'),**read('practice')},read('courses')
maps={k:read(k) for k in 'tw tw_ranges tw_rivers world observations drift monthly zones potential sections water landforms plates'.split()}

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
        self.assertTrue(Path('workshop/exam.txt').is_file())
        self.assertNotIn('exam.html',Path('workshop/guide.txt').read_text())
        self.assertTrue(Path('exam.html').is_file())
        for b in banks.values():
            for item in b['items'].values():
                if 'xy' not in item:
                    self.assertIn(b['group'],['profile','monthly','zones','potential'])
                    lon,lat=item['ll']
                    self.assertTrue(-180<=lon<=180 and -90<=lat<=90)
                    continue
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
                        if rows[0][0] in read('practice'):
                            from xml.etree.ElementTree import fromstring
                            for svg in (quiz,key,blank):fromstring(svg)
                            self.assertIn('參考解答',key)
                            self.assertNotIn('參考解答',quiz+blank)
                            continue
                        for r in rows:
                            label='>'+banks[r[0]]['items'][r[idx]]['name']+'<'
                            self.assertIn(label,key)
                            self.assertNotIn(label,quiz)
                            self.assertNotIn(label,blank)
                        self.assertEqual(re.findall('<circle [^>]+>',quiz),re.findall('<circle [^>]+>',key))
                        self.assertEqual('北回歸線' in key or '赤道 0°' in key,level!='hard')
    def test_strict_teacher_pool(self):
        cfg=dict(config(courses[0],2,1),counts={'tw_ranges':2},pools={'tw_ranges':['jade','snow','ali']})
        for seed in range(25):
            rows=[r for _,g in plan(dict(cfg,seed=str(seed)),courses,banks) for r in g]
            self.assertEqual({i for row in rows for i in row[1:]},{'snow','jade','ali'})
        for pool in [[],['ali'],['ali','ali'],['outside','jade']]:
            with self.assertRaises(ValueError):plan(dict(cfg,pools={'tw_ranges':pool}),courses,banks)
        # Three handpicked climate questions must not trigger the default stratified draw.
        c=next(v for v in courses if v['id']=='weather')
        pool=['CL05','CL10','CL11']
        pages=plan(dict(config(c,3,43),pools={'climate':pool}),courses,banks)
        self.assertEqual({x for _,page in pages for r in page for x in r[1:]},set(pool))
    def test_recommended(self):
        for code,hit in read('recommendations').items():
            c=next(v for v in courses if v['id']==hit['course'])
            self.assertIn(code,[r['code'] for r in c['related']])
            counts={k:int(n) for k,n in (p.split(':') for p in hit['topics'].split(','))}
            self.assertTrue(plan(dict(config(c,1,43),grade=hit['grade'],counts=counts),courses,banks))
    def test_geodata(self):
        coords={tuple(i['ll']) for b in banks.values() for i in b['items'].values()}
        self.assertGreaterEqual(len(coords),200)
        climate=json.loads(Path('spatial/climate.geojson').read_text())['features']
        for k,(t,r) in maps['monthly'].items():
            p=climate[int(k[1:])]['properties']
            self.assertEqual((t,r),(p['temp_c'],p['rain_mm_day']))
        for k,section in maps['sections'].items():
            self.assertEqual(len(section['z']),115)
            self.assertTrue(section['paths']['500'])

    def test_balanced(self):
        from workshop.publish import render,compact
        self.assertIn(compact(),Path("workshop/exam.txt").read_text())
        for file in ('index.html','charts.html','core.html','ready.txt','ai.html'):
            public=Path(file).read_text()
            self.assertIn('studio',public)
            for archived in ('exam.html','inquiry.html','check.html','甲乙卷','組卷'):
                self.assertNotIn(archived,public)
        self.assertEqual(render(),Path('workshop/assign.html').read_text())
        for c in courses:
            for seed in range(9):
                cfg=dict(config(c,1+seed%6,seed),balance='1')
                pages=plan(cfg,courses,banks,maps)
                self.assertEqual(pages,plan(cfg,courses,banks,maps))
                for k,n in cfg['counts'].items():
                    rows=[r for _,page in pages for r in page if r[0]==k]
                    a,b=[{r[f] for r in rows} for f in (1,2)]
                    self.assertEqual((len(a),len(b),len(a&b)),(n,n,max(0,2*n-len(banks[k]['items']))))
