"""Check registered URLs against packets and run the same Python renderer as Pyodide."""
import json
import unittest
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as XML
import wdi49 as wb
from teaching_guide import load,SITE

class WorldBrowser(unittest.TestCase):
    def test_all_menus(self):
        routes=0
        for file in wb.DIR.glob('WB-*.json'):
            k=file.stem
            menu=load(file)
            raw=Path('library/data/world/'+k+'.json').read_bytes()
            self.assertEqual(menu['sha256'],sha256(raw).hexdigest())
            self.assertEqual(bool(menu['routes']),k not in wb.HOLD)
            self.assertEqual(menu['default_url'],menu['routes'].get(menu['default']))
            if k not in wb.EXTRA:continue
            packet=json.loads(raw)
            options=menu['routes']
            self.assertEqual(set(options),set(menu['labels']))
            self.assertIn(menu['default'],options)
            self.assertEqual(menu['count'],len(options))
            for opt,url in options.items():
                self.assertEqual(url,SITE+'core.html?id='+k+'&plot='+opt)
                kind,key=opt.split('.',1)
                self.assertEqual(kind,menu['kind'])
                if kind in ('base','local'):
                    r=next(x for x in packet['rows'] if x[0]==key)
                    self.assertGreaterEqual(sum(v!=None for v in r[1:]),3)
                else:
                    self.assertIn(key,packet['fields'][1:])
                routes+=1
        self.assertEqual(routes,20005)

    def test_default_graphics(self):
        env={}
        for f in ('chart','stat_plot','core_plot','print_svg'):
            exec(Path(f+'.py').read_text(),env)
        geo=Path('geo/world.json').read_text()
        seen=set()
        for k in sorted(wb.EXTRA):
            with self.subTest(card=k):
                m=load(wb.DIR/(k+'.json'))
                packet=load('library/data/world/'+k+'.json')
                c=dict(id=k,group='world',charts=m['routes'],indicators=m['labels'],title=m['title'],limit=m['limit'],render49=m['kind'])
                svg,note=json.loads(env['core_chart'](c,packet,m['default'],geo))
                self.assertIn(k,svg)
                self.assertTrue(note)
                self.assertIn('data-part="title"',svg)
                self.assertNotIn('>nan<',svg)
                if m['kind']=='rain':self.assertNotIn('按當年',svg)
                if m['kind'] not in seen:
                    XML.fromstring(env['print_svg'](svg))
                    seen.add(m['kind'])
                XML.fromstring(svg)
        self.assertEqual(len(seen),7)

    def test_world_copy(self):
        import subprocess
        js=Path('core.js').read_text()
        program=js[js.index('function filterWorld'):js.index('function shareRows')]
        subprocess.run(['node','-e',program+r"""
const same=require('node:assert').deepStrictEqual
const test=terms=>filterWorld('ISO\t2022\t2023',['JPN\t4\t7','COG\t2023\t9'],{JPN:'日本',COG:'剛果共和國'},terms)
same(test(['日本','2023']),['ISO\t2023',['JPN\t7']])
same(test(['jpn','2023']),test(['日本','2023']))
same(test(['2023']),['ISO\t2023',['JPN\t7','COG\t9']])
same(test(['2024'])[1],[])
"""],check=True)
