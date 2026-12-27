import json
from pathlib import Path
import unittest
from unittest.mock import patch
import chart
import geoteach as g


def read(path):
    return json.loads(Path(path).read_text())


class Ready(unittest.TestCase):
    def test_index_to_python(self):
        idx=read('api/ready.json')
        routes={r['url']:r for r in read('api/charts.json')}
        cards=read('api/cards.json')
        seen=set()
        self.assertEqual({p.stem for p in Path('api/ready').glob('*.json')},set(g.PACKETS))
        for group in idx['topics']:
            items=read(group['url'].removeprefix(g.SITE))['items']
            self.assertEqual(group['count'],len(items))
            for item in items:
                key=item['card']
                self.assertNotIn(key,seen)
                seen.add(key)
                self.assertEqual(cards[key]['ready'],item['packet'])
                p=g.load_packet(key,Path(item['packet'].removeprefix(g.SITE)).read_bytes())
                for f in ['count','period','unit','fields','credit','source','terms','limit','routes','python','command']:
                    self.assertTrue(p[f],(key,f))
                if p['access']=='snapshot':
                    original=read('api/'+key+'.json')
                    self.assertEqual(p['rows'],original)
                    table=read('api/tables/'+key+'.json')
                    for field in ['source','credit','terms','fields','limit','period','unit']:
                        self.assertEqual(p[field],table[field])
                else:
                    self.assertEqual(key,'R3901')
                    self.assertIsNone(p['rows'])
                for name,b in p['boundaries'].items():
                    self.assertTrue(b['source'] and b['credit'] and b['terms'] and b['format'])
                    self.assertEqual(b['shapes'],read('districts.json' if name=='districts' else 'geo/'+name+'.json'))
                for number,r in enumerate(p['routes'],1):
                    route=routes.pop(r['url'])
                    self.assertTrue(route.items() <= r.items())
                    self.assertEqual(number,r['number'])
                    self.assertTrue(r['analysis'])
                    geo=r['geo']
                    if geo:self.assertTrue(r['rule'] and 'unmatched' in r)
                    if p['access']=='snapshot':
                        shapes=p['boundaries'][geo]['shapes'] if geo else {}
                        drawing,note,*optional_table=g.plot(p,number)
                        self.assertEqual([drawing,note,*optional_table],json.loads(chart.render(route,'',shapes,original)),(key,number))
        self.assertFalse(routes)
        self.assertEqual(seen,{k for k,v in cards.items() if v['access'] in ('csv','live')})

    def test_reject(self):
        raw=Path('api/ready/C49.json').read_bytes()
        for bad in [raw[:-1],raw.replace(b'2025',b'2024')]:
            with self.assertRaises(ValueError):g.load_packet('C49',bad)
        with self.assertRaises(ValueError):g.load_packet('C08',raw)
        for i in [0,-1,len(json.loads(raw)['routes'])+1]:
            with self.assertRaises(ValueError):g.plot(g.load_packet('C49',raw),i)
        with patch.object(g,'urlopen',side_effect=OSError):
            with self.assertRaises(ValueError):g.plot(read('api/ready/R3901.json'),1)

    def test_quick(self):
        from decimal import Decimal
        quick=read('api/ready.json')['quick']
        self.assertLess(Path('api/ready.json').stat().st_size,32000)
        self.assertEqual(len(quick),len({q['card'] for q in quick}))
        for q in quick:
            p=read(q['packet'].removeprefix(g.SITE))
            self.assertEqual(q['source'],p['source'])
            urls={r['url'] for r in p['routes']}
            for name,value in q.items():
                if name.startswith('plot'):
                    for url in value.values() if isinstance(value,dict) else [value]:
                        self.assertIn(url,urls)
            if 'rows' in q:self.assertEqual(q['rows'],p['rows'])
            if 'count' in q:self.assertEqual(q['count'],p['count'])
            if 'max_ha' in q:
                for i,unit in [(2,'ha'),(3,'kg')]:
                    top=max(Decimal(v[i]) for v in p['rows'])
                    self.assertEqual(q['max_'+unit],[[v[0],v[i]] for v in p['rows'] if Decimal(v[i])==top])
                    self.assertEqual(next(r for r in p['routes'] if r['url']==q['plot_'+unit])['meta']['column'],i)
            if 'subtotals' in q:self.assertEqual(q['subtotals'],read('api/R3901-summary.json')['rows'])

    def test_text_entry(self):
        entry=Path('ready.txt').read_text()
        for q in read('api/ready.json')['quick']:
            self.assertIn(q['packet'],entry)
            for name,value in q.items():
                if name.startswith('plot'):
                    for url in value.values() if isinstance(value,dict) else [value]:
                        self.assertIn(url,entry)
            for row in q.get('rows',q.get('subtotals',[])):
                self.assertIn(' | '.join(map(str,row)),entry)

    def test_teacher_link(self):
        for page in ('index.html','handoff.html'):
            self.assertIn('>'+g.SITE+'ready.txt?v=36.1</span>',Path(page).read_text())
        self.assertIn('api/ready.json',Path('handoff.html').read_text())
