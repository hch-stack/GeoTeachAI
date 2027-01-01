"""Offline regression tests for the five physical geography teaching maps."""
from hashlib import sha256
import re
import unittest
from xml.etree import ElementTree as ET

import nature42 as maps

class NaturalGeography(unittest.TestCase):
    def test_cropped_grids(self):
        expected={
            'africa':'6a4edd13e2076c4a5e2f9f7f457c18eae6f3f60ee0275603a0764b488cc0dc55',
            'australia':'a357feb8c53255471937d0e4d361938b7026f8e67d3c0dc82f00442d2c266052',
            'australia2024':'cf650bb6f83fde6ea1b3a384a60d52861752ddeaa0e7a369fd79224f3d88dc10',
            'taiwan':'c40c5a0e882edca3eed17e10a83fa9f60a2c918d382aa04a659ed40b3722085f'
        }
        for key,digest in expected.items():
            text=(maps.OUT/(key+'.txt')).read_text()
            self.assertEqual(sha256(text.encode()).hexdigest(),digest)
            w,s,e,n,d=maps.GRIDS[key]
            self.assertEqual(len(text.splitlines()),round((n-s)/d))
            self.assertEqual({len(line) for line in text.splitlines()},{round((e-w)/d)})
            self.assertIn('0',text)

    def test_both_print_versions(self):
        for key,(title,year,credit,limit,_) in maps.MAPS.items():
            geometry=[]
            for bw in (False,True):
                svg=maps.render(key,bw)
                file=maps.OUT/(key+('-bw' if bw else '')+'.svg')
                self.assertEqual(file.read_text(),svg)
                for info in [title,year,credit,limit]:
                    self.assertIn(info,svg)
                root=ET.fromstring(svg)
                paths=[e.get('d') for e in root.findall('.//{*}path')]
                self.assertGreater(len(paths),6)
                geometry.append(paths)
                if bw:
                    for color in re.findall('#([0-9a-f]{6})',svg):
                        self.assertEqual(color,color[:2]*3)
            self.assertEqual(*geometry)

    def test_periods_and_links(self):
        page=maps.page()
        self.assertEqual((maps.OUT/'index.html').read_text(),page)
        for text in ('2024 年 1 月','1991–2020','未繪流域界線','CHIRPS','CC BY 4.0','公眾領域'):
            self.assertIn(text,page)
        for url in re.findall('(?:src|href)="([^"]+)"',page):
            if url.startswith('#'):
                self.assertIn('id="'+url[1:]+'"',page)
            elif not url.startswith('https://'):
                self.assertTrue((maps.OUT/url).is_file(),url)
