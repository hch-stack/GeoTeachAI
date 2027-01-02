import csv,json,unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT='https://hch-stack.github.io/GeoTeachAI/'
def load(path):
    return json.loads(Path(path).read_bytes())

class StandardGallery(unittest.TestCase):
    def test_files(self):
        rows=load('standard/index.json')['items']
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
        self.assertEqual({r['unit'] for r in rows},{'全球氣候','全球洋流','臺灣氣候','臺灣地形','地形判讀','全球板塊','人口地理'})
        for r in rows:
            self.assertIn(r['files']['svg'],Path('standard/start.txt').read_text())
            self.assertTrue(r['source'] and r['limit'] and r['codes'])
            for code,url in r['course_refs'].items():
                self.assertEqual(load(url.removeprefix(ROOT))['code'],code)
                self.assertTrue(Path('lessons',Path(url).stem+'.html').is_file())
            sizes=set()
            for k in ['svg','bw','practice','blank']:
                sizes.add(ET.parse(r['files'][k].removeprefix(ROOT)).getroot().attrib['viewBox'])
            self.assertEqual(len(sizes),1)
            self.assertTrue(Path(r['files']['csv'].removeprefix(ROOT)).stat().st_size>50)

    def test_currents(self):
        self.assertEqual(Path('standard/ocean/drifters-bw.svg').read_bytes(),Path('outlines/svg/currents.svg').read_bytes())
        dots=ET.parse('outlines/svg/currents.svg').findall('.//{*}circle[@r="4"]')
        src=load('workshop/observations.json')
        self.assertEqual(len(dots),10)
        for dot,o in zip(dots,src.values()):
            x,y=float(dot.get('cx')),float(dot.get('cy'))
            self.assertTrue(50<x<1490 and 90<y<810)
            self.assertAlmostEqual(((x-50)/4+17+180)%360-180,o['lon'])
            self.assertAlmostEqual((450-y)/4,o['lat'])

    def test_population_quakes(self):
        for k in ['ageing','cityages','pacific']:
            with open('standard/society/'+k+'.csv',encoding='utf-8-sig') as f:
                rows=list(csv.reader(f))[1:]
            if k=='pacific':
                self.assertEqual(len({r[0] for r in rows}),651)
                self.assertTrue(all(float(r[4])>=6 for r in rows))
            else:
                for r in rows:
                    self.assertEqual(int(r[1]),sum(map(int,r[2:5])))
                    self.assertAlmostEqual(sum(map(float,r[5:])),100,places=2)

    def test_units(self):
        rows=load('standard/index.json')['items']
        self.assertEqual(len(rows),29)
        for r in rows:
            p=Path(r['unit_index'].removeprefix(ROOT))
            self.assertLess(p.stat().st_size,8000)
            for url in [*r['files'].values(),r['url']]:
                self.assertIn(url,p.read_text())
            self.assertIn(r['unit_index'],Path('standard/start.txt').read_text())

    def test_streams(self):
        import math
        for name,n in [('cold',894),('monsoon',372),('counterflow',286)]:
            with open('standard/streams/'+name+'.csv',encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),n)
            expected=[math.degrees(math.atan2(-v,u)) for row in rows
                      for u,v in [(float(row['east_m_s']),float(row['north_m_s']))] if math.hypot(u,v)>=.05]
            actual=[float(el.get('transform').split('rotate(')[1].split(')')[0])
                    for el in ET.parse('standard/streams/'+name+'.svg').iter()
                    if 'rotate(' in el.get('transform','')]
            self.assertEqual(len(expected),len(actual))
            for a,b in zip(expected,actual):self.assertAlmostEqual(a,b,delta=.0051)
            picked=[r for r in rows if r['highlight']=='1']
            self.assertEqual(len(picked),1 if name=='counterflow' else 2)
            if name=='monsoon':
                self.assertEqual([r['period'] for r in picked],['1','7'])
                self.assertLess(float(picked[0]['east_m_s']),0)
                self.assertGreater(float(picked[1]['east_m_s']),0)

    def test_temperature(self):
        raw=load('standard/isotherms/sample.json')
        with open('standard/isotherms/isotherms.csv',encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))[1:]
        self.assertEqual(len(rows),864)
        for i,(lat,lon,step,m,*values) in enumerate(rows):
            r=raw[m]
            self.assertAlmostEqual(float(lat),r['y']-(i%432)*r['step'])
            self.assertEqual(float(lon),r['x'])
            self.assertEqual(len(values),340)
            self.assertEqual([round(float(v)*20) for v in values],[2*v-5463 for v in r['values'][i%432]])

    def test_pyramid(self):
        with open('standard/models/pyramid.csv',encoding='utf-8-sig') as f:
            groups=[int(m)+int(w) for _,m,w in list(csv.reader(f))[1:]]
        self.assertEqual((len(groups),sum(groups),sum(groups[13:])),(21,23299132,4673155))
