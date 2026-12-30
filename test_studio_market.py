import csv
import json
from itertools import combinations
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring
from print_svg import print_svg
from studio_market import configurations

def read(path):
    return json.loads(Path(path+'.json').read_text())

class MarketMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ns={}
        exec('\n'.join(Path(name+'.py').read_text() for name in ('chart','stat_plot','studio_market')),ns)
        cls.draw=staticmethod(ns['render'])
        cls.geo=read('geo/county')
        cls.overlay=read('overlay-tw')
        cls.cfg=configurations()

    def test_residual_and_reference_layers(self):
        for k,weight,proportion in [('C45','62991383','15.58'),('C46','30111826','20.30')]:
            rows=read('api/'+k)
            with Path('samples/'+k+'.csv').open(encoding='utf-8-sig') as f:
                self.assertEqual([r[:4] for r in list(csv.reader(f))[1:]],rows)
            cfg,=self.cfg[k]
            for size in range(len(cfg['layers'])+1):
                for layers in combinations(cfg['layers'],size):
                    s,note,table=json.loads(self.draw(dict(cfg,layers=list(layers)),rows,self.geo,self.overlay if layers else None))
                    self.assertEqual(len(table),12)
                    self.assertIn(['其他',weight+' 公斤',proportion+'%'],table)
                    self.assertIn(proportion+'%',s)
                    self.assertIn(cfg['limit'],note)
                    self.assertIn('未列縣市不等於零',s)
                    self.assertIn('連江縣 缺資料',s)
                    self.assertEqual(len([x for x in fromstring(s).findall('.//{*}circle') if x.find('{*}title') is not None]),11)
                    if 'rail' in layers:
                        self.assertLess(s.rindex('<circle cx='),s.index('<g id="tra-stations">'))
                    if 'weather' in layers:self.assertEqual(s.count('<title>氣象署 '),620)
                    if size in (0,4,len(cfg['layers'])):self.assertTrue(fromstring(print_svg(s)).tag.endswith('svg'))

    def test_fail_closed(self):
        cfg=self.cfg['C45'][0]
        rows=read('api/C45')
        for update in [dict(id='C46'),dict(year='2024'),dict(unit='%'),dict(kind='shade'),dict(layers=['cities'])]:
            with self.assertRaises(ValueError):self.draw(dict(cfg,**update),rows,self.geo,self.overlay)
        with self.assertRaises(ValueError):self.draw(cfg,rows[:-1],self.geo,self.overlay)
        with self.assertRaises(ValueError):self.draw(cfg,rows,read('geo/town'),self.overlay)
