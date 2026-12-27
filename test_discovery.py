import json
from collections import Counter,defaultdict
from pathlib import Path
import unittest
from urllib.parse import urlsplit

BASE='https://hch-stack.github.io/GeoTeachAI/'


def read(url):
    assert url.startswith(BASE)
    return json.loads(Path(url[len(BASE):]).read_text())


class Discovery(unittest.TestCase):
    def test_routes(self):
        catalog=read(read(BASE+'index.json')['resources']['discovery'])
        cards=read(BASE+'api/cards.json')
        hosts=defaultdict(set)
        seen=[]
        external=[]
        for group in catalog['topics']:
            count=0
            for page in group['pages']:
                rows=read(page['url'])
                self.assertTrue(0<len(rows)<=32)
                self.assertEqual(Counter(d['kind'] for d in rows),page['kinds'])
                for row in rows:
                    count+=1
                    k=row['id']
                    seen.append(k)
                    d=cards[k]
                    self.assertEqual(group['key'],d['browse'])
                    self.assertEqual(row['links'],d['links'])
                    self.assertIn(row['kind'],catalog['kinds'])
                    if d['access']=='csv':
                        self.assertEqual(read(row['packet'])['card'],k)
                    else:
                        self.assertNotIn('packet',row)
                    if 'provider' in row:
                        self.assertTrue(all(row[f] for f in ('checked','limit','terms')))
                        external.append(dict(**row,topic=group['key']))
                    for url in row['links']:
                        hosts[urlsplit(url).hostname].add(k)
            self.assertEqual(count,group['count'])
        self.assertCountEqual(seen,list(cards))
        self.assertEqual(catalog['count'],len(cards))
        self.assertEqual(catalog['host_count'],len(hosts))
        self.assertEqual(read(catalog['hosts']),{k:sorted(v) for k,v in hosts.items()})
        self.assertEqual(read(catalog['external']),external)

    def test_sidra_invalid(self):
        import chart
        row=dict(NC='3',D1C='11',D1N='x',V='1',D2C='93',D3C='2022',MN='Pessoas')
        for changes in ({},{'D3C':'2023'},{'D2C':'92'},{'MN':'%'}):
            with self.assertRaises(AssertionError):
                chart.draw('R3901',json.dumps([{'D1C':'header'}]+[dict(row,**changes)]*27))

    def test_agriculture(self):
        directory=read(BASE+'api/agriculture.json')
        cards=read(BASE+'api/cards.json')
        rows=[v for g in directory['groups'] for v in g['items']]
        keys=[v['id'] for v in rows]
        self.assertEqual(len(keys),len(set(keys)))
        self.assertTrue({k for k in cards if k.startswith('AG')}<=set(keys))
        forms=[v for v in rows if v['kind']=='form']
        self.assertEqual(len(forms),17)
        for row in forms:
            ex=row['example']
            self.assertEqual(ex['method'],'POST')
            self.assertTrue(ex['url'].startswith('https://agr.afa.gov.tw/afa/'))
            self.assertEqual(ex['params'].get('accountingyear') or ex['params']['accountingyearE'],'114')
            self.assertIn(ex['url'],Path('cards/'+row['id']+'.txt').read_text())
        for row in rows:
            self.assertEqual(row['links'],cards[row['id']]['links'])
            if row['kind']=='csv':
                self.assertEqual(read(row['packet'])['card'],row['id'])
