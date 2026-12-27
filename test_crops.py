import hashlib
import json
from pathlib import Path
import unittest
import chart


def load(name):
    return json.loads(Path(name+'.json').read_text())


class CropChecks(unittest.TestCase):
    def test_complete_packets(self):
        audit=load('api/crop-audit')
        self.assertEqual(len(audit['differences']),12)
        for scale,size,count in [('county',22,185),('town',368,2306)]:
            pack=load('api/crops-'+scale)
            self.assertEqual(len(pack['districts']),size)
            self.assertEqual(len(pack['series']),10)
            self.assertEqual(sum(s['count'] for s in pack['series'].values()),count)
            for code,item in pack['series'].items():
                key=item['card']
                self.assertEqual(hashlib.sha256(Path('samples/'+key+'.csv').read_bytes()).hexdigest(),audit['csv_sha256'][key])
                actual={(d['code'],d['name']):d['values'][code] for d in pack['districts'] if d['values'][code] is not None}
                self.assertEqual(actual,{(c,n):dict(area_ha=float(a),production_kg=int(b)) for n,c,a,b in load('api/'+key)})
                self.assertEqual(set(item['maps'].values()),{r['url'] for r in load('api/'+key+'-links')})

    def test_mismatch_and_missing(self):
        rows=load('api/FARM601C')
        route=load('api/FARM601C-links')[1]
        shapes=load('geo/county')
        svg,_,table=json.loads(chart.render(route,'',shapes,rows))
        self.assertEqual(table[0],['屏東縣','109,704,627公斤'])
        self.assertEqual(svg.count('缺資料'),1)
        for bad in [rows[:-1],rows[1:]+[rows[1]]]:
            with self.assertRaises(AssertionError):chart.render(route,'',shapes,bad)
        rows[0][1]=rows[1][1]
        with self.assertRaises(AssertionError):chart.render(route,'',shapes,rows)
