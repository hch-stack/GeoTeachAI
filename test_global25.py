import json,unittest
from pathlib import Path
from spatial import analyze as g
from spatial.recommend import suggest

class AddedLayers(unittest.TestCase):
    def test_sources(self):
        candidates=json.loads(Path('review/second.json').read_text())
        self.assertEqual(len(candidates),568)
        for k,r in candidates.items():
            card=json.loads(Path('review',k+'.json').read_text())
            self.assertEqual(card['candidate'],r)
            self.assertNotIn(r['url'],card['sources'])
            if k in ('G-GE5105','G-GE5106'):
                self.assertTrue(r['independent_observation_programs'])
                self.assertEqual(card['status'],'獨立觀測，處理方法有別')
                continue
            self.assertEqual(card['independence'],'未確認')
            self.assertTrue(r['scope'] and r['provider'])
            self.assertIn('候選可讀' if r['checked'] else '待核',card['status'])
    def test_cover(self):
        result=list(g.select('soil',['cover']))
        self.assertEqual(len(result),20)
        for row in result:
            self.assertEqual(len(row['sand']),3)
            self.assertEqual(row['cover'][0]['tile'],row['card'])
        self.assertEqual(g.join(0,0,['cover'])['cover'],[])
    def test_geology(self):
        self.assertEqual(g.period_candidates(None,None),[])
        self.assertEqual(g.period_candidates(0,2.58),['Quaternary'])
        self.assertEqual(len(list(g.select('geology',['ice']))),29)
        self.assertEqual(len(list(g.select('volcano',[]))),436)
        with self.assertRaises(ValueError):list(g.select('volcano',[],year=2025))
    def test_rules(self):
        a=suggest('台灣農業與土壤是否有因果關係？','比較鄉鎮')
        self.assertTrue({'soil','agri'}<={r['id'] for r in a['choices']})
        self.assertEqual(a['custom'],'比較鄉鎮')
        self.assertTrue(suggest('預測明天地震')['warnings'])
        self.assertTrue(suggest('冰川退縮')['warnings'])
        self.assertTrue(suggest('幫我畫一張圖')['ask'])
        for r in json.loads(Path('spatial/methods.json').read_text()):
            self.assertTrue(set(r['layers'])<=set(g.INDEX))
