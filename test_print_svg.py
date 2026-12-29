import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from print_svg import print_svg
from chart import svg

class PrintVersion(unittest.TestCase):
    def convert(self,body):
        out=print_svg(svg(body,680))
        root=ET.fromstring(out)
        for tag in root.iter():
            for attr in ('fill','stroke'):
                v=tag.get(attr,'')
                if v.startswith('#'):
                    self.assertRegex(v,r'^#(?:([0-9a-f])\1\1|([0-9a-f]{2})\2\2)$')
                if v.startswith('url(#'):
                    self.assertIsNotNone(root.find('.//*[@id="'+v[5:-1]+'"]'))
        return out

    def test_existing_maps(self):
        for k in ('C49','R3901'):
            color=Path(k+'.svg').read_text()
            bw=Path(k+'-bw.svg').read_text()
            self.assertEqual(bw,print_svg(color))
            self.assertNotEqual(color,bw)
            self.assertEqual(list(ET.fromstring(color).itertext()),list(ET.fromstring(bw).itertext()))
            for tag in ('path','rect','circle'):
                def shape(data):
                    return [[x.get(p) for p in ('d','x','y','width','height','r')] for x in ET.fromstring(data).iter('{*}'+tag)]
                self.assertEqual(shape(color),shape(bw))

    def test_legend(self):
        for palette in ['e2f4ee 9edccd 53baae 1c8387 084b5e dadfe0',
                        '914609 edb461 f7f5ed 78c7cd 14537b d7dddd',
                        '09613e af7844 c1cf62 efb434 bd4356 a9a5a0 c4ebf0 236fa2 37a6a2 724990 f0cca0 e5e8e3']:
            colors=palette.split()
            out=self.convert(''.join(f'<rect width="17" height="17" fill="#{c}"/><path d="M1 2L3 4" fill="#{c}"/>' for c in colors))
            tags=list(ET.fromstring(out))[2:]
            self.assertEqual(len(tags),len(colors)*2)
            self.assertEqual(len({t.get('fill') for t in tags}),len(colors))
            self.assertEqual([x.get('fill') for x in tags[::2]],[x.get('fill') for x in tags[1::2]])
            self.assertIn('url(#gt-up',tags[-1].get('fill'))

    def test_markers_and_annotations(self):
        out=self.convert('<circle fill="#601775" cx="7" cy="18" r="5"><title>樣點 &amp; A</title></circle><polyline stroke="#12587a" points="4,8 9,7"/><text fill="#172283">維持資料 #123456</text>')
        self.assertIn('樣點 &amp; A',out)
        self.assertIn('維持資料 #123456',out)
        self.assertIn('stroke-dasharray="9 5"',out)
        self.assertIn('translate(7 18)',out)

    def test_contour_key(self):
        out=self.convert('<path fill="none" stroke="#1a72ac" stroke-width="1.25" d="M1,1L1,2M1,2L1,3M816,22h36"/>')
        self.assertIn('M1,1L1,2L1,3M816,22h36',out)
        self.assertIn('stroke-dasharray="8 4"',out)

    def test_print_entry_points(self):
        source=Path('print_svg.py').read_text()
        bundle=Path('print.js').read_text()
        self.assertIn(json.dumps(source,ensure_ascii=False),bundle)
        for f in ('index','core','stats','spatial/lab','spatial/nature','spatial/explore','spatial/groups36','spatial/compare'):
            self.assertIn('print.js',Path(f+'.html').read_text())
        for f in ('core.js','studio.js','stats.js','GeoTeachAI.html','spatial/groups36.html','spatial/area35.js','spatial/compare.js','spatial/lab.js','spatial/nature.js','spatial/explore.js'):
            self.assertIn('attachPrint',Path(f).read_text())
        self.assertIn(bundle,Path('GeoTeachAI.html').read_text())
        for f in ('geoteach.py','draw.py'):
            self.assertIn(source,Path(f).read_text())
