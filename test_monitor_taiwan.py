"""離線測試。官方原表使用縮小的測試樣本，CI 不必連線。"""
import hashlib
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import monitor_taiwan as tw


MOI = """statistic_yyy,site_id,people_total,area,population_density
統計年,區域別,年底人口數,土地面積,人口密度
114,高雄市茂林區,1846,194,9.515463918
114,東沙群島,… ,2.38,…
114,南沙群島,… ,0.5045,…
""".encode()
FARM = ''.join('<tr><td>' + '</td><td>'.join(row) + '</td></tr>' for row in [
    ['年度：114', '期作：\n全年作', '作物：香蕉', '縣市：全部'],
    ['縣市名稱', '種植面積', '結實面積', '每公頃收量', '收量'],
    ['公頃', '公頃', '公斤', '公斤'],
    ['台北市', '8.14', '8.14', '10,709', '87,168'],
    ['合　　計', '14,769.84', '13,907.99', '20,574', '286,139,737'],
]).encode()
RAIN = ('站名,年月,' + ','.join(f'{day}日雨量' for day in range(1, 32))
        + '\n測站,201712,' + '1,' * 31
        + '\n測站,202402,' + '0,' * 27 + '--,1.5,0,0,'
        + '\n測站,202601,' + '1,' * 31).encode()


class TaiwanAudit(unittest.TestCase):
    def test_published_baselines(self):
        counts = {}
        for key, url, _ in tw.sources():
            self.assertTrue(url.startswith('https://'))
            data = tw.index(tw.baseline(key))
            counts[key] = (len(data), sum(v is None for v in data.values()))
        self.assertEqual(counts, {'T36114': (1104, 0), 'FARM601C': (42, 0), '160487': (96951, 1)})

    def test_original_tables(self):
        self.assertEqual(list(tw.index(tw.population(MOI)).values()),
                         [1846, Decimal('194.0'), Decimal('9.515463918')])
        self.assertEqual(tw.index(tw.bananas(FARM)), {
            ('臺北市', tw.FARM_FIELDS[0]): Decimal('8.14'),
            ('臺北市', tw.FARM_FIELDS[1]): 87168})
        rain = tw.index(tw.rainfall(RAIN))
        self.assertEqual(len(rain), 29)
        self.assertEqual(rain['測站', '2024-02-01 雨量（毫米）'], 0)
        self.assertIsNone(rain['測站', '2024-02-28 雨量（毫米）'])
        self.assertEqual(rain['測站', '2024-02-29 雨量（毫米）'], Decimal('1.5'))

    def test_invalid_sources(self):
        for parse, raw in [
            (tw.population, MOI.replace(b'114', b'113')),
            (tw.population, MOI + MOI.splitlines(keepends=True)[2]),
            (tw.bananas, FARM.replace('香蕉'.encode(), '鳳梨'.encode())),
            (tw.bananas, FARM.replace(b'87,168', b'87,16')),
            (tw.rainfall, RAIN.replace(b'202402', b'202302')),
            (tw.rainfall, RAIN.replace(b'1.5', b'NaN')),
        ]:
            with self.subTest(parse=parse), self.assertRaises(ValueError):
                tw.index(parse(raw))

    @patch('monitor_taiwan.urlopen')
    def test_reject_unexpected_origin(self, request):
        with self.assertRaises(tw.SourceError):
            tw.download('https://example.org/dataset')
        request.assert_not_called()
        response = request.return_value.__enter__.return_value
        response.status = 200
        response.url = 'https://example.org/login'
        with self.assertRaises(tw.SourceError):
            tw.download(tw.RAIN_URL)
        response.read.assert_not_called()

    def test_changes_including_null_and_zero(self):
        old = {('A', '1'): 1, ('B', '1'): 2, ('C', '1'): None, ('D', '1'): 0}
        new = {('A', '1'): 2, ('C', '1'): 0, ('D', '1'): None, ('E', '1'): 4}
        rows = list(tw.differences('資料', '網址', old, new))
        self.assertEqual([r[0] for r in rows], ['數值改變', '缺列', '數值改變', '缺值', '新增紀錄'])
        self.assertEqual(rows[2][-2:], [None, 0])

    @patch('monitor_taiwan.download', side_effect=[TimeoutError(), FARM, RAIN.replace(b'1.5', b'5')])
    @patch('monitor_taiwan.baseline', side_effect=[tw.population(MOI), tw.bananas(FARM), tw.rainfall(RAIN)])
    def test_independent_reports(self, baseline, download):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            rows = tw.check_taiwan(Path(folder))
            audit = json.loads(Path(folder, 'taiwan.json').read_bytes())
        self.assertEqual([r[0] for r in rows], ['資料讀取失敗', '一致', '數值改變'])
        self.assertEqual(rows[2][3:], ['測站', '2024-02-29 雨量（毫米）', Decimal('1.5'), 5])
        self.assertEqual(audit[0]['error'], 'TimeoutError')
        self.assertNotIn('differences', audit[0])
        self.assertEqual(audit[1]['sha256'], hashlib.sha256(FARM).hexdigest())
        self.assertEqual(audit[2]['differences'], 1)
