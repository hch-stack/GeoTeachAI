import json
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


def load(path):
    return json.loads(Path(path).read_bytes())


class Atlas(unittest.TestCase):
    index=load('outlines/index.json')
    cards=index['cards']
    groups=index['groups']
    base='https://hch-stack.github.io/GeoTeachAI/'

    def test_coverage(self):
        anchors=load('outlines/anchors.json')
        for group,src,prefix in [('country','world',''),('town','town','town-'),('county','county','county-')]:
            codes={f['properties']['code'] for f in load('gis/'+src+'.geojson')['features']}
            self.assertEqual(set(self.groups[group]),{prefix+code for code in codes})
            if group!='country':
                self.assertEqual(set(anchors['tw-'+group]),codes)
        self.assertEqual(len(anchors['tw-town']),368)
        for k in self.groups['county']:
            self.assertEqual(set(anchors[k]),{c for c in anchors['tw-town'] if c.startswith(k[7:])})
        for k in self.groups['county']+self.groups['country']+self.groups['town']:
            geo=load('outlines/geo/'+k+'.geojson')
            expected=set(anchors[k]) if k.startswith('county-') else {k.removeprefix('town-')}
            self.assertEqual({f['properties']['code'] for f in geo['features']},expected)

    def test_pages(self):
        for k,c in self.cards.items():
            self.assertEqual(c['page'],self.base+'blank.html?base='+k)
            if 'geojson' in c:
                self.assertTrue(Path(c['geojson'].removeprefix(self.base)).is_file(),k)
            svg=ET.parse(c['svg'].removeprefix(self.base))
            labels=''.join(t.text or '' for g in svg.findall('.//*[@class="graticule"]') for t in g.findall('.//{*}text'))
            self.assertRegex(labels,r'°[EW]',k)
            self.assertRegex(labels,r'°[NS]',k)
            self.assertIsNotNone(svg.find('.//*[@id="map-title"]'),k)
            if k=='tw-town':
                self.assertEqual(len(svg.findall('.//*[@data-code]')),368)

    def test_courses(self):
        courses=load('outlines/courses.json')
        self.assertIn('yushan',courses['地Bb-Ⅴ-3']['maps'])
        curriculum=Path('curriculum.html').read_text()
        for code,c in courses.items():
            self.assertIn(c['url'].removeprefix(self.base),curriculum,code)
            self.assertEqual(c['svg'],[self.cards[k]['svg'] for k in c['maps']])
        self.assertIn('outlines/start.txt',Path('index.html').read_text())
        self.assertTrue(Path('outlines/start.txt').is_file())

    def test_contours(self):
        obj=load('outlines/geo/yushan.geojson')
        meta=obj['metadata']
        lon,lat=meta['center']
        self.assertEqual(meta['radius_m'],10000)
        self.assertEqual(meta['interval_m'],100)
        self.assertEqual(len(meta['source']),2)
        distances=[]
        for f in obj['features']:
            self.assertEqual(f['properties']['elev_m']%100,0)
            self.assertEqual(f['geometry']['type'],'MultiLineString')
            for line in f['geometry']['coordinates']:
                self.assertGreaterEqual(len(line),2)
                for x,y in line:
                    distances.append(math.hypot((x-lon)*102100,(y-lat)*110760))
        self.assertTrue(9990 < max(distances) < 10030)
