import unittest
from decimal import Decimal
import check_wdi48 as wb
from teaching_guide import load
from test_find43 import Reader

class WorldEvidence(unittest.TestCase):
    def test_no_promotion_on_gaps_or_precision(self):
        key='WB-SP.DYN.TFRT.IN'
        r=load(wb.AUDIT)['cards'][key]
        self.assertTrue(wb.passed(key,r))
        for field,value in [('exact',0),('csv_sha256',''),('json_sha256',''),('name_match',False),
                            ('changed',1),('added',1),('missing',1),('absent',1),('precision',1)]:
            self.assertFalse(wb.passed(key,dict(r,**{field:value})),field)
        self.assertEqual(wb.classify(None,0),'added')
        self.assertEqual(wb.classify(0,None),'missing')
        self.assertEqual(wb.classify(0,Decimal('0.00000000001')),'changed')
        self.assertEqual(wb.classify(Decimal(1),Decimal('1.00000000001')),'precision')

    def test_scope(self):
        audit=load(wb.AUDIT)
        q=load('guide/quality.json')
        self.assertEqual(set(audit['cards']),set(wb.LABELS))
        for k,r in audit['cards'].items():
            self.assertEqual(wb.passed(k,r),q['cards'][k]=='B',k)
            if q['cards'][k]=='B':
                proof=q['evidence'][k]
                self.assertEqual((proof['checks'],proof['blanks']),(r['exact'],r['blank']))
                self.assertEqual(proof['original'],wb.SOURCE)
                self.assertEqual(proof['member_date'],audit['member_date'])

    def test_no_invented_routes(self):
        methods=load('quick/methods.json')['methods']
        groups={k:t for t,keys in methods.items() for k in keys}
        self.assertEqual(set(groups),set(wb.recommendations()))
        geo={r[0] for r in load('geo/world.json') if not r[0].startswith('_')}
        for k in wb.LABELS:
            c=load('shelf/item/'+k+'.json')
            self.assertEqual(k in groups,not c['settings']['plots'])
            if k not in groups:continue
            a=c['chart_review']
            self.assertEqual(a['default_url'] is None,groups[k] in ('資料表','暫緩製圖'))
            self.assertEqual(a['chart'],groups[k])
            self.assertIn(a['limit'],Reader('quick/'+k+'.html').visible)
            years,data=wb.local(k)
            self.assertEqual(years,[v[0] for v in a['coverage']])
            for i,(_,count,mapped,distinct) in enumerate(a['coverage']):
                values={e:r[i] for e,r in data.items() if r[i] is not None}
                self.assertEqual(count,len(values))
                self.assertEqual(mapped,len(geo & values.keys()))
                self.assertEqual(distinct,len({values[e] for e in geo & values.keys()}))
            if a['chart']=='分級符號圖':
                self.assertEqual(a['negative_cells'],0)
            if '本幣' in c['title_zh']:
                self.assertIn(a['chart'],['資料表','單一經濟體時間圖'])
        self.assertEqual(groups['WB-AG.LND.PRCP.MM'],'長期平均分層設色圖')
        self.assertEqual(groups['WB-EG.ELC.RNWX.KH'],'暫緩製圖')
        self.assertEqual(groups['WB-FP.WPI.TOTL'],'資料表')

    def test_lesson_status_matches_shelf(self):
        cards=load('guide/quality.json')
        count=0
        for lesson in load('api/curriculum.json')['items']:
            for ref in lesson['selection']['resources']:
                key=ref['id']
                if key not in wb.LABELS:
                    continue
                count+=1
                self.assertEqual(ref['quality'],cards['legend'][cards['cards'][key]])
                self.assertEqual(ref.get('checked'),cards['evidence'].get(key,{}).get('date'))
        self.assertGreater(count,0)
