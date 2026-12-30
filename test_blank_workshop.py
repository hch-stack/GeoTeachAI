import unittest,json,re
from pathlib import Path
from xml.etree import ElementTree as ET
from workshop.sheet import deal,symbols,sheet,archive,document
from zipfile import ZipFile
from io import BytesIO

def read(k):return json.loads(Path('workshop',k+'.json').read_text())

def options(k,m):
    return dict(region=k,box=[0,0,m['w'],m['h']],pool=list(m['points']),layers=m['layers'],n=min(len(m['points']),10),draw='random',seed='42',form='A',pair=True,mode='quiz',labels='abc',custom='',layout='side',style='bw',title=True,crop=False,notes=[],moves={},legend=True)

class Workshop(unittest.TestCase):
    def test_deal(self):
        for k,m in read('regions').items():
            pool=list(m['points'])
            for n in range(1,len(pool)+1):
                for i in range(20):
                    a,b=deal(pool,n,str(i),True)
                    self.assertEqual((a,b),deal(pool,n,str(i),True))
                    self.assertNotEqual(a,b)
                    self.assertEqual(len(set(a)),n)
                    self.assertEqual(len(set(b)),n)
                    self.assertEqual(len(set(a)&set(b)),max(0,2*n-len(pool)))
    def test_sheets(self):
        for k,m in read('regions').items():
            d=read(k)
            for name,v in m.items():
                if name!='bounds':self.assertEqual(v,d[name])
            self.assertEqual(set(d['paths']),set(m['layers'])|{'land'})
            q=options(k,m)
            for form in 'AB':
                for style in ['bw','color']:
                    tests=[sheet(d,dict(q,form=form,style=style,mode=mode)) for mode in ('blank','quiz','key')]
                    blank,quiz,key=tests
                    self.assertEqual(quiz['placed'],key['placed'])
                    self.assertEqual(quiz['order'],key['order'])
                    def geometry(s):return re.findall(r' d="([^"]+)"',s['svg'].split('</svg>')[0])
                    self.assertEqual(geometry(blank),geometry(quiz))
                    self.assertEqual(geometry(quiz),geometry(key))
                    for s in tests:
                        ET.fromstring(s['svg'])
                        self.assertNotIn('<title',s['svg'])
                        if style=='bw':
                            for col in re.findall('#([A-Fa-f0-9]{3,6})"',s['svg']):
                                self.assertEqual(col,col[:len(col)//3]*3)
                    for place in key['order']:
                        label=d['points'][place][0]
                        self.assertIn('>'+label+'<',key['svg'])
                        for s in blank,quiz:self.assertNotIn('>'+label+'<',s['svg'])
            for layout in ('inline','map','side'):
                result=sheet(d,dict(q,layout=layout,n=len(q['pool'])))
                self.assertEqual(len(result['placed']),len(q['pool']))
    def test_url_and_labels(self):
        self.assertEqual(symbols('custom',2,'天,地'),['天','地'])
        for kind in ('abc','num','han','circle'):
            self.assertEqual(len(set(symbols(kind,20,''))),20)
        for bad in ('a,a','a','<,>','1,2,3'):
            with self.assertRaises(ValueError):symbols('custom',2,bad)
        m=read('tw')
        q=options('tw',m)
        for change in [dict(n=20),dict(pool=['bogus']),dict(layers=['fake']),dict(box=[0,0,5,1])]:
            with self.assertRaises(ValueError):sheet(m,dict(q,**change))
        edited=sheet(m,dict(q,notes=[['text',50,160,50,160,'<script>']]))
        self.assertIn('&lt;script&gt;',edited['svg'])
        self.assertEqual(len(ZipFile(BytesIO(archive([('map.svg',edited['svg'])]))).namelist()),1)
        self.assertTrue(document([(800,600,b'')],False).startswith(b'%PDF'))
    def test_public_catalog(self):
        guide=Path('workshop/guide.txt').read_text()
        self.assertLess(len(guide.encode()),12000)
        for k,v in read('regions').items():
            self.assertIn('region='+k+' ',guide)
            for code,point in v['points'].items():self.assertIn(code+'='+point[0],guide)
        for f in ['index.html','ready.txt','index.json','api/guide.json']:
            self.assertIn('studio/',Path(f).read_text())
            self.assertNotIn('workshop/guide.txt',Path(f).read_text())

class BaseMaps(unittest.TestCase):
    def test_question_free(self):
        for k,m in read('regions').items():
            for style in ('bw','color'):
                cfg=dict(options(k,m),mode='blank',plain=True,layout='map',pair=False,style=style)
                source=sheet(read(k),cfg)['svg']
                ET.fromstring(source)
                for phrase in ['姓名','答案','作答','請自行','空白卷','填圖練習','自由定位']:
                    self.assertNotIn(phrase,source,k)
