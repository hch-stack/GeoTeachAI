import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring
from studio_local import configurations

def read(path):
    return json.loads(Path(path+'.json').read_text())

class LocalMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ns={}
        exec('\n'.join(Path(name+'.py').read_text() for name in ('chart','stat_plot','studio_local')),ns)
        cls.draw=staticmethod(ns['render'])
        cls.cfgs=configurations()
        cls.geo={kind:read('geo/'+kind) for kind in ['town','county']}
        cls.overlay=dict(read('overlay-tw'),local=read('local-layers')['areas'])

    def test_registered_metrics(self):
        self.assertEqual(len(self.cfgs),28)
        self.assertEqual(sum(map(len,self.cfgs.values())),61)
        for card,cfgs in self.cfgs.items():
            self.assertEqual(len(cfgs),len({c['metric'] for c in cfgs}))
            rows=read(('studio-tw/' if card.startswith('TW') else 'api/')+card)
            for cfg in cfgs:
                self.assertEqual(cfg['id'],card)
                self.assertEqual(cfg['kind'],'shade' if card.startswith('TW') or card=='C22' else 'proportional')
                for layers in ([[],cfg['layers']] if cfg['layers'] else [[]]):
                    canvas,note,table=json.loads(self.draw(dict(cfg,layers=layers),rows,self.geo[cfg['geo']],self.overlay if layers else None))
                    svg=fromstring(canvas)
                    self.assertIn(cfg['title'],''.join(svg.itertext()))
                    self.assertIn(cfg['limit'],note)
                    self.assertEqual(len(table),29 if cfg['geo']=='town' else 6 if card=='T3804' else 22)
                    if 'latitude' in layers:self.assertIn('北緯 23.5°',note)
                    if card=='C111' and cfg['column']==4:self.assertIn(['臺中市豐原區','1009726 公斤'],table)
                    if card=='C43' and cfg['metric']=='甘藍產量':self.assertIn(['臺中市豐原區','15600.0 公斤'],table)
                    if card=='T3804':
                        self.assertNotIn('嘉義縣',dict(table))
                        self.assertIn('嘉義縣 缺資料',canvas)
                    if card=='TWCR2025':self.assertIn(['臺北市','2595.26 件／十萬人口'],table)

    def test_rejection(self):
        cfg=self.cfgs['C111'][0]
        rows=read('api/C111')
        for update in [dict(geo='county'),dict(kind='shade'),dict(year='2011'),dict(layers=['latitude'])]:
            with self.assertRaises(ValueError):self.draw(dict(cfg,**update),rows,self.geo['town'],self.overlay)
        with self.assertRaises(ValueError):self.draw(cfg,rows[:-1],self.geo['town'],None)
        with self.assertRaises(ValueError):self.draw(cfg,rows,self.geo['county'],None)
        with self.assertRaises(ValueError):self.draw(self.cfgs['TWCR2025'][0],read('studio-tw/TWCR2024'),self.geo['county'],self.overlay)
