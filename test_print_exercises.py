"""Validate the actual A4 exercise SVG, including otherwise empty practice sheets."""
import unittest
from xml.etree.ElementTree import fromstring
from test_exam import banks,maps
from workshop.practice import draw_practice


class TestPrintExercises(unittest.TestCase):
    def test_practice(self):
        for g in ('zones','potential','monthly','profile'):
            for code,item in banks[g]['items'].items():
                for mode in ('quiz','blank','key'):
                    cfg=dict(style='bw',level='easy',pair=True)
                    svg=draw_practice(cfg,g,item,code,maps,0,1,'A',mode)
                    root=fromstring(svg)
                    self.assertEqual('參考解答' in svg,mode=='key')
                    if g=='monthly':
                        for y in ('201','636'):
                            self.assertEqual(len(root.findall(f'.//{{*}}text[@y="{y}"]')),13)
                        self.assertEqual(len(root.findall('.//{*}rect[@width="42"]')),0 if mode=='blank' else 12)
                    elif g=='profile':
                        z=maps['sections'][code]['z']
                        labels=root.findall('.//{*}text[@y="402"]')
                        self.assertEqual([t.text for t in labels],[f'{max(0,z[i])} m' for i in range(0,115,19)])
                    else:
                        self.assertEqual('黑點' in svg,mode!='blank')
                        for i in range(len(maps[g])):
                            self.assertIn(f'url(#map{i})',svg)
                            self.assertIn(f'url(#legend{i})',svg)
