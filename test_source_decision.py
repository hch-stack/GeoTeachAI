from pathlib import Path
import json
from unittest import TestCase
from urllib.parse import parse_qs,urlsplit
from official.choose import choose,verify
from unittest.mock import patch

def read(path):
    return json.loads(Path(path).read_text())

class Selection(TestCase):
    def test_all_official_routes(self):
        records=read('official/route.json')['series']
        refs=read('official/sources.json')
        self.assertEqual(len(records),13)
        seen=set()
        for label,row in records.items():
            a=refs[row['key']]
            targets={records[b]['key'] for b in row['compare']}
            self.assertEqual(targets,({v['key'] for v in records.values()} & set(a['same_year']))|{k for k in a['same_indicator'] if refs[k]['year']<a['year']})
            for other in ['',*row['compare']]:
                result=choose(label,other,read=read)
                self.assertEqual(result['action'],'snapshot')
                u=urlsplit(result['map'])
                self.assertEqual(u.fragment,'map')
                self.assertEqual(parse_qs(u.query),{'官方':[label],**({'比較':[other]} if other else {})})
                self.assertEqual({k:result['evidence'][0][k] for k in a},a)
                seen.add(result['map'])
        self.assertEqual(len(seen),38)

    def test_refuse_wrong_year_and_scope(self):
        self.assertEqual(choose('2022年全球森林占土地面積','2020年全球可耕地占土地面積',read=read)['action'],'stop')
        self.assertEqual(choose('亞洲年降水量',read=read)['action'],'clarify')
        result=choose('2022年亞洲實測年降水量',topic='降水',read=read)
        self.assertEqual(result['action'],'verify_external')
        self.assertTrue(result['candidates'])
        self.assertNotIn('map',result)
        name=next(iter(read('studio/zh.json')))
        self.assertEqual(choose(name,read=read)['action'],'builtin')

    def test_finder(self):
        refs=read('official/sources.json')
        index=read('official/finder.json')
        seen=set()
        for item in index['series']:
            self.assertLess(Path(item['url'].split('GeoTeachAI/')[1]).stat().st_size,24000)
            for year in item['years']:
                result=choose(year+'年'+item['label'],read=read)
                first=result['evidence'][0]
                self.assertEqual(first['map'],result['map'])
                self.assertEqual(first['csv_sha256'],refs[first['key']]['csv_sha256'])
                seen.add(first['key'])
        self.assertEqual(seen,set(refs))
        result=choose('請畫2025年台灣各鄉鎮市區香蕉全年產量',read=read)
        self.assertEqual(result['evidence'][0]['key'],'twlocal601harvest2025')
        result['map']+='wrong'
        with self.assertRaises(ValueError):verify(result)
        self.assertEqual(choose('2022年全球年降水量',read=read)['action'],'clarify')
        self.assertEqual(choose('2022年全球總人口','2023年臺灣鄉鎮市區年底戶籍人口數',read=read)['action'],'stop')

    def test_verification_gate(self):
        result=choose('2022年全球森林占土地面積',read=read)
        with patch('official.convert.download',return_value=b'corrupt'):
            with self.assertRaises(ValueError):verify(result)
        result['evidence'][0]['download']='https://example.org/'
        with patch('official.convert.download') as request:
            with self.assertRaises(ValueError):verify(result)
            request.assert_not_called()
