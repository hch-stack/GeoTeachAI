"""Run python rank_audit.py first, then python -m unittest test_rank_audit."""
import base64
import unittest
from decimal import Decimal
from rank_audit import ROOT, OUT, read, csv_rows, audit


class RankTests(unittest.TestCase):
    def test_decimal_and_missing(self):
        values = ['-1','0','0.00','-1','',None,'NaN','Infinity','--',
                  '1.00000000000000000001','1']
        pairs = [(str(i), v) for i,v in enumerate(values)]
        g = audit('2022','指標','人',pairs)
        self.assertEqual(g['rank'], [5,3,3,5,0,0,0,0,0,1,2])
        self.assertEqual(g['min']['names'],['0','3'])
        self.assertEqual(g['missing'],5)
        self.assertEqual(audit('2022','指標','人',pairs[1:3])['rank'],[1,1])
        for p in [pairs[:1], pairs[4:8], [pairs[0]]*2]:
            self.assertNotIn('rank', audit('2022','指標','人',p))

    def test_inventory(self):
        x = read('rank/index.json')
        self.assertEqual(set(x['cards']),set(read('tables/cards.json')))
        official = {r['key'] for p in (ROOT/'official/groups').glob('*.json')
                    for r in read(p).values()}
        self.assertEqual(set(x['official']),official)
        for section in ('cards','official'):
            records = list(x[section].values())
            self.assertEqual(x['ranked'][section],sum(c['status']=='ranked' for c in records))
            for c in records:
                self.assertEqual(c['status']=='unavailable',bool(c.get('reason')))
                if c['status']=='ranked':
                    self.assertTrue((OUT/c['file']).is_file())
        self.assertLessEqual(sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()),25_000_000)

    def test_grouping(self):
        def groups(k):
            return read('rank/data/'+k+'.json')['groups']
        self.assertEqual(len(groups('CL01')),24)
        self.assertEqual(len(groups('RG01')),30)
        self.assertTrue(all(g['valid']==3 for g in groups('RG01')))
        self.assertTrue(all('reason' in g for g in groups('RG02')))
        self.assertTrue(all('rank64' not in g for g in groups('WB-NY.GDP.MKTP.CN')))
        self.assertEqual(len(groups('C42')),9)
        self.assertTrue(all(g['valid']<=7 for g in groups('regions')))
        self.assertEqual(set(g['unit'] for g in groups('C54')),{'公頃','戶'})

    def test_all_outputs(self):
        for p in (OUT/'data').glob('*.json'):
            d = read(p)
            source = OUT / d['source']
            self.assertTrue(source.is_file())
            if p.name.startswith('WB-'):
                head, rows = csv_rows(source)
            for g in d['groups']:
                if 'reason' in g:
                    self.assertNotIn('max',g)
                    continue
                if 'rank64' in g:
                    ranks = list(base64.b64decode(g['rank64']))
                    names = [r[0] for r in rows]
                    col = head.index(g['period'])
                    vals = [r[col] for r in rows]
                else:
                    ranks, names, vals = g['rank'],d['labels'][g['labels']],g['value']
                self.assertEqual(len(names),len(ranks))
                self.assertEqual(len(vals),len(ranks))
                self.assertEqual(ranks.count(0),g['missing'])
                clean = [(Decimal(v),i) for i,v in enumerate(vals) if v not in ('',None)]
                self.assertEqual(len(clean),g['valid'])
                expected = {v:i for i,(v,_) in reversed(list(enumerate(sorted(clean,reverse=True),1)))}
                self.assertTrue(all(expected[v]==ranks[i] for v,i in clean),p)
                for k,fn in [('max',max),('min',min)]:
                    top = fn(expected)
                    self.assertEqual(Decimal(g[k]['value']),top)
                    self.assertEqual(g[k]['names'],[names[i] for v,i in clean if v==top])


if __name__=='__main__':
    unittest.main()
