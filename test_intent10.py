from pathlib import Path
from official.intent import resolve,rank_association
from official import choose
import json,unittest

def read(p):
    return json.loads(Path(p).read_text())

class IntentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.finder=read('official/finder.json')

    def test_free_questions(self):
        for line in Path('questions10.txt').read_text().splitlines():
            q,expected=line.split('|')
            with self.subTest(q=q):
                r=resolve(q,self.finder)
                if expected=='?':
                    self.assertEqual(r['action'],'clarify')
                    self.assertNotIn('labels',r)
                    continue
                self.assertEqual(r['action'],'resolved')
                response=choose.choose(*r['labels'],read=read)
                self.assertEqual([a['key'] for a in response['evidence']],expected.split(','))
                self.assertLessEqual(len(r['layers']),2)
    def test_limits(self):
        for q in ('2022年全球總人口加上鐵路','2020年世界各國人口和都市人口是否有關','2020年全球各國人口成長率','2023年臺灣鄉鎮香蕉產量疊加城鎮、河川、緯線','2022年臺灣各鄉鎮扶養比不要河川'):
            self.assertEqual(resolve(q,self.finder)['action'],'clarify')
        r=resolve('比較2023年世界各國上網率和人均GDP（當期美元）是否有關，疊加河川與緯線',self.finder)
        self.assertEqual(r['layers'],['rivers','latitude'])
    def test_rank(self):
        self.assertEqual(rank_association([('a',3,10),('b',1,30),('c',2,20)]),-1)
        self.assertAlmostEqual(rank_association([('a',1,10),('b',1,20),('c',3,30)]),0.866,places=4)
        self.assertIsNone(rank_association([('a',1,1),('b',1,2),('c',1,3)]))
