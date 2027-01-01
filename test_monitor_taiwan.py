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


class FarmRecovery(unittest.TestCase):
    def setUp(self):
        self.records = tw.read('guide/checks.json')
        self.record = next(r for r in self.records if r['id']=='FARM601C')
        self.record['checked_at'] = (tw.datetime.now(tw.timezone.utc) - tw.timedelta(days=1)).isoformat()
        self.read = tw.read

    def run_farm(self, responses, allow_recent=True, baseline=None):
        def read(path):
            return self.records if path == 'guide/checks.json' else self.read(path)
        source = ('FARM601C', tw.FARM_PAGE, tw.bananas)
        baseline = list(tw.baseline('FARM601C')) if baseline is None else baseline
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), \
             patch('monitor_retry.sleep'), patch.object(tw,'read',side_effect=read), \
             patch.object(tw,'sources',return_value=[source]), patch.object(tw,'baseline',return_value=baseline), \
             patch.object(tw,'download',side_effect=responses) as fetch:
            rows = tw.check_taiwan(Path(folder),allow_recent=allow_recent)
            audit, = json.loads(Path(folder,'taiwan.json').read_bytes())
            return rows, audit, [c.args[0] for c in fetch.call_args_list]

    def test_live_alternate_still_checks_values(self):
        original = list(tw.bananas(FARM))
        changed = FARM.replace(b'87,168',b'87,169')
        for errors, urls in [([], [tw.FARM_PAGE]), ([TimeoutError()], [tw.FARM_PAGE,tw.FARM_EXPORT])]:
            rows, audit, requests = self.run_farm(errors+[changed], baseline=original)
            self.assertEqual(requests, urls)
            self.assertEqual(rows[0][:3], ['數值改變','FARM601C',urls[-1]])
            self.assertEqual(rows[0][-2:], [87168,87169])
            self.assertEqual(audit['sha256'],hashlib.sha256(changed).hexdigest())
            self.assertNotIn('prior_check',audit)

    def test_push_discloses_prior_check_and_failed_downloads(self):
        error = tw.URLError(OSError(tw.ENETUNREACH,'internal details'))
        rows, audit, calls = self.run_farm([error,error])
        self.assertEqual(calls,[tw.FARM_PAGE,tw.FARM_EXPORT])
        self.assertEqual(rows[0][0],tw.RECENT)
        self.assertIn('ENETUNREACH',rows[0][-1])
        self.assertNotIn('internal details',rows[0][-1])
        self.assertEqual(audit['prior_check']['checked_at'],self.record['checked_at'])
        self.assertIn('expires_at',audit['prior_check'])
        self.assertEqual(len(audit['network_errors']),2)
        for field in ('checked_at','sha256','differences'):
            self.assertNotIn(field,audit)

    def test_fail_closed(self):
        from ssl import SSLCertVerificationError
        failures = [
            [tw.HTTPError(tw.FARM_PAGE,429,'',{},None)],
            [tw.URLError(SSLCertVerificationError())],
            [FARM.replace('香蕉'.encode(),'鳳梨'.encode())],
            [TimeoutError(),tw.HTTPError(tw.FARM_EXPORT,403,'',{},None)],
            [TimeoutError(),FARM.replace('公斤'.encode(),'公噸'.encode())],
        ]
        for responses in failures:
            with self.subTest(responses=responses):
                rows, audit, _ = self.run_farm(responses)
                self.assertEqual(rows[0][0],'資料讀取失敗')
                self.assertNotIn('prior_check',audit)
        rows, _, _ = self.run_farm([TimeoutError(),TimeoutError()],allow_recent=False)
        self.assertEqual(rows[0][0],'資料讀取失敗')

    def test_reject_stale_future_or_changed_proof(self):
        now = tw.datetime.now(tw.timezone.utc)
        for field,value in [('checked_at',(now-tw.timedelta(days=7)).isoformat()),
                            ('checked_at',(now+tw.timedelta(hours=1)).isoformat()),
                            ('local_sha256','f'*64),('sha256','0'*64),('url',tw.FARM_EXPORT),
                            ('expected_numbers',40),('expected_nulls',1),('differences',1)]:
            with self.subTest(field=field), patch.dict(self.record,{field:value}):
                rows, _, _ = self.run_farm([TimeoutError(),TimeoutError()])
                self.assertEqual(rows[0][0],'資料讀取失敗')

    def test_push_only_and_visible_summary(self):
        import os
        import runpy
        import sys
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), \
             patch('audit42.scheduled', return_value=[]), patch('monitor_retry.sleep'), \
             patch.object(tw,'sources',return_value=[('FARM601C',tw.FARM_PAGE,tw.bananas)]), \
             patch.object(tw,'download',side_effect=TimeoutError()), \
             patch.object(tw,'read',side_effect=lambda p: self.records if p=='guide/checks.json' else self.read(p)), \
             patch.object(sys,'argv',['monitor.py','--scope','taiwan','--output-dir',folder]):
            for event in ('push','schedule','workflow_dispatch',''):
                summary = Path(folder, event+'.md')
                env = dict(GITHUB_STEP_SUMMARY=str(summary), GITHUB_EVENT_NAME=event, GEOTEACH_EXTENDED='')
                with self.subTest(event=event), patch.dict(os.environ,env), self.assertRaises(SystemExit) as result:
                    runpy.run_path('monitor.py',run_name='__main__')
                self.assertEqual(result.exception.code,0 if event=='push' else 1)
                text = summary.read_text(encoding='utf-8')
                if event == 'push':
                    self.assertIn(tw.RECENT,text)
                    self.assertIn('七日效期至',text)
                    self.assertIn('本次未取得原表',text)
                else:
                    self.assertIn('資料讀取失敗',text)
                    self.assertNotIn(tw.RECENT,text)
