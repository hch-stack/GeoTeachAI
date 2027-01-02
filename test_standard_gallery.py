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
        self.assertEqual({r['unit'] for r in rows},{'全球氣候','臺灣氣候','臺灣地形','地形判讀','全球板塊','人口地理'})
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
