"""Verify the bilingual layer and walk every lookup path against its original card."""
import unittest
from pathlib import Path
from teaching_guide import load, SITE
from wdi47 import LABELS
from test_find43 import Reader

def read(url):
    assert url.startswith(SITE)
    return load(url[len(SITE):])

class Catalog47(unittest.TestCase):
    def test_bilingual(self):
        search={r[0]:r for r in load('find-core.json')['rows'] if r[1]=='world'}
        self.assertEqual(set(LABELS),set(search))
        self.assertEqual(LABELS,load('quick/zh.json'))
        self.assertEqual(len({v['zh'] for v in LABELS.values()}),len(LABELS))
        for key,z in LABELS.items():
            raw=load('library/data/world/'+key+'.json')
            self.assertEqual(raw['title'].split('｜')[-1],z['en'])
            self.assertRegex(z['zh'],r'[一-鿿]')
            self.assertEqual(search[key][3],z['zh'])
            for s in [z['en'],z['keywords']]:
                self.assertIn(s,search[key][4])
            self.assertEqual(load('shelf/item/'+key+'.json')['title_zh'],z['zh'])
            for path in ['answers/'+key+'.txt','quick/'+key+'.html','digest/'+key+'.html']:
                self.assertIn(z['zh'],Path(path).read_text(),path)
        for term,code in [('少子化','SP.DYN.TFRT.IN'),('扶老比','SP.POP.DPND.OL'),
                          ('人口老化','SP.POP.65UP.TO.ZS'),('降雨量','AG.LND.PRCP.MM'),
                          ('都市化','SP.URB.TOTL.IN.ZS'),('人均GDP','NY.GDP.PCAP.CD'),('貧富差距','SI.POV.GINI')]:
            self.assertIn(term,search['WB-'+code][4])
        self.assertIn('‰',LABELS['WB-SP.DYN.CBRT.IN']['zh'])
        self.assertIn('長期平均',LABELS['WB-AG.LND.PRCP.MM']['zh'])
        self.assertNotIn('%',LABELS['WB-SP.POP.65UP.TO']['zh'])
        self.assertIn('%',LABELS['WB-SP.POP.65UP.TO.ZS']['zh'])

    def test_small_world_parts(self):
        idx=load('quick/index.json')
        terms=read(idx['world_terms'])['terms']
        for key,z in LABELS.items():
            for term in z['keywords'].split():
                self.assertIn(key,terms[term])
        for topic in load('quick/world.json'):
            rows=[]
            for chunk in read(topic['parts']):
                part=read(chunk['index'])
                self.assertLessEqual(len(part),16)
                self.assertEqual(len(part),chunk['count'])
                rows.extend(part)
            self.assertEqual(rows,read(topic['index']))

    def test_catalog(self):
        main=load('quick/index.json')['subjects']['catalog']
        groups=read(main['index'])['groups']
        cards=load('shelf/cards.json')
        self.assertEqual(len(cards),main['count'])
        seen=set()
        for group,g in groups.items():
            ids=[]
            chunks=read(g['index'])
            if g.get('segmented'):
                chunks=[x for seg in chunks for x in read(seg['index'])]
            for chunk in chunks:
                rows=read(chunk['index'])
                if group=='world':
                    ids.extend(row['id'] for row in rows)
                    continue
                doc=Reader(chunk['html'][len(SITE):])
                for row in rows:
                    key=row['id']
                    ids.append(key)
                    c=read(row['settings'])
                    self.assertEqual(c['id'],key)
                    self.assertEqual(c['period'],row['period'])
                    self.assertEqual(c['status'],row['status'])
                    self.assertEqual(c['quality']['code'],row['quality'])
                    self.assertIn(row['source'],c['sources'])
                    self.assertEqual(c['csv'],row.get('csv'))
                    plots=set(row.get('plots',{}).values())
                    if row['quality'] in ('D','E'):
                        self.assertFalse(plots or row.get('values'))
                    else:
                        self.assertEqual(plots,set(c['settings']['plots'].values())|{x['url'] for x in c['settings']['charts']})
                    for u in [row['source'],row['settings'],*plots]:
                        self.assertIn(u,doc.urls)
            self.assertEqual(len(ids),g['count'])
            self.assertEqual(set(ids),{k for k,v in cards.items() if v['group']==group})
            seen.update(ids)
        self.assertEqual(seen,set(cards))
