import unittest,json
from pathlib import Path
from xml.etree import ElementTree as ET
from spatial import nature
from collections import Counter

def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

class Nature(unittest.TestCase):
    def test_route(self):
        cards=read('api/cards.json')
        visited=[]
        for topic in read('guide/index.json'):
            url=topic['url'].split('GeoTeachAI/')[1]
            self.assertIn(topic['url'],Path('guide/start.txt').read_text())
            for p in topic['pages']:
                self.assertIn(p['url'],Path(url).read_text())
                page=Path(p['url'].split('GeoTeachAI/')[1])
                self.assertLess(page.stat().st_size,8000)
                lines=page.read_text().splitlines()[1:]
                self.assertEqual(len(lines),p['count'])
                self.assertLessEqual(len(lines),16)
                for line in lines:
                    k=line.split()[0]
                    visited.append(k)
                    dest=line.split()[-1].split('GeoTeachAI/')[1]
                    self.assertTrue(Path(dest).is_file())
                    self.assertEqual(dest,('lite/' if 'ready' in cards[k] else 'cards/')+k+'.txt')
        self.assertCountEqual(visited,list(cards))
    def test_combinations(self):
        data=read('spatial/nature.json')
        self.assertEqual(sum(len(t['options']) for t in data),109)
        for a in data:
            k=a['key']
            for opt in a['options']:
                i=opt['id']
                self.assertIn(f'nature.html?area={k}&view={i}',Path('spatial/focus-'+k+'.txt').read_text())
                if k in nature.REGIONS:
                    v=nature.region(k,i)
                    self.assertEqual(len(v),len({tuple(r[2:4]) for r in v}))
                else:
                    v=nature.land(k,i)
                    self.assertEqual(sum(x[1] for x in v['classes']),v['valid'])
                    self.assertEqual(v['valid']+v['missing'],14400)
                self.assertEqual(v,opt['values'])
                if opt==a['options'][0]:
                    out=json.loads(nature.render(k,i))
                    self.assertEqual(out['values'],v)
                    ET.fromstring(out['svg'])
        self.assertEqual([r[5] for r in nature.region('tw',1)],['淡水河','田寮河','保力溪'])
        self.assertEqual(nature.land('ZS01',0)['classes'][0][1],11144)
    def test_observations(self):
        r=read('review/sensors.json')['rows']
        self.assertEqual(len({(x[0],x[1]) for x in r}),55)
        self.assertEqual(round(sum(abs(x[4]-x[5]) for x in r)/len(r),4),0.0409)
        signals=read('review/waveforms.json')['observations']
        self.assertEqual(len({r['operator'] for r in signals}),4)
        for s in signals:
            a=s['ratio_per_second']
            self.assertEqual(len(a),100)
            self.assertEqual(next(i for i in range(98) if min(x or 0 for x in a[i:i+3])>=10),s['first_threshold_second'])
            self.assertEqual(a.count(None),75 if s['channel'].startswith('TW.') else 0)
