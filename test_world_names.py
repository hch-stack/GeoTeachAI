"""World-map display labels are independent of the Natural Earth and WDI join keys."""
import json
from hashlib import sha256
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring

import chart

def read(key):
    return json.loads(Path(key+'.json').read_bytes())

class TaiwanWorldNames(unittest.TestCase):
    def test_all_labels(self):
        labels=read('geo/world-tw')
        self.assertEqual(labels,chart.WORLD_TW)
        codes={r[0] for r in read('geo/world')}
        self.assertEqual(len(codes),242)
        self.assertEqual(set(labels)-codes,{'CHI','GIB','XKX'})
        self.assertFalse(codes-set(labels))
        for k in {c['id'] for c in read('api/stat-all').values() if c.get('geo')=='world'}:
            for name,code,*_ in read('api/'+k):
                self.assertEqual(labels[code],name,(code,k))
        for key,name in dict(TWN='臺灣',NZL='紐西蘭',ZWE='辛巴威',PLW='帛琉',SWZ='史瓦帝尼',ITA='義大利',LAO='寮國',KAZ='哈薩克',NER='尼日',NGA='奈及利亞',CIV='象牙海岸').items():
            self.assertEqual(labels[key],name)

    def test_render_and_preserve_unmatched(self):
        shapes=read('geo/world')
        values={r[1]:float(r[3]) for r in read('api/C02')}
        body,_,note=chart.cartography(shapes,values,'fixed',world=True)
        labels=[t.text for t in fromstring('<svg>'+body+'</svg>').findall('.//title')]
        self.assertEqual(len(labels),len(shapes))
        for title,(code,*_) in zip(labels,shapes):
            self.assertTrue(title.startswith(code+' '+chart.WORLD_TW[code]+' '),title)
        self.assertIn('_KOS 科索沃 缺資料',labels)
        self.assertIn('TWN 臺灣 缺資料',labels)
        self.assertIn('XKX',note)
        self.assertEqual(shapes,read('geo/world'))

    def test_lite_and_full_programs(self):
        self.assertIn(Path('chart.py').read_text(),Path('geoteach.py').read_text())
        runner=Path('draw.py').read_text()
        for i in range(16):
            path=Path(f'lite/files-{i}.json')
            self.assertIn(sha256(path.read_bytes()).hexdigest(),runner)
            digests=json.loads(path.read_bytes())
            for key in ('chart.py','geo/world.json'):
                self.assertEqual(digests[key],sha256(Path(key).read_bytes()).hexdigest())

    def test_direct_and_core(self):
        items=read('direct/world')['items']
        labels=Path('direct/world.txt').read_text()
        for code,(name,*_) in items.items():
            self.assertEqual(name,chart.WORLD_TW[code])
            self.assertIn(name+' | world/'+code+'-1.txt',labels)
        scope=vars(chart).copy()
        exec(Path('core_plot.py').read_text(),scope)
        packet=dict(fields=['code','pct'],rows=[[r[1],r[3]] for r in read('api/C02')])
        svg,_=scope['international']({},packet,'pct',Path('geo/world.json').read_text())
        for text in [svg,Path('world.svg').read_text()]:
            self.assertIn('ZWE 辛巴威 ',text)
            self.assertIn('TWN 臺灣 ',text)
            self.assertNotIn('津巴布韦',text)
