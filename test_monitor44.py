"""Offline fixtures for both rice scales and the four CWA tables."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import audit42
import monitor44 as m


def rice_html(url):
    query = parse_qs(urlsplit(url).query)
    town = 'desc_asc' in query
    crop = int(query['crop'][0][1:])
    condition = ['年度：114', '期作：全年作', '作物：' + m.RICE[crop - 1]]
    condition += ['縣市/鄉鎮：全部鄉鎮', '排序：由大到小'] if town else ['縣市：全部']
    header = ['縣市鄉鎮名稱' if town else '縣市名稱', '實際種植面積', '收穫面積', '無收穫面積',
              '稻穀總產量', '稻穀單位產量', '糙米總產量', '糙米單位產量']
    rows = [['稻作'], condition, header, ['公頃'] * 3 + ['公斤'] * 4]
    # Split fixture values evenly over two crops. All other crops contain explicit zeros.
    for place, _, area, kg in m.read('api/FARMRICE' + ('T' if town else 'C') + '.json'):
        if crop > 2:
            area = kg = '0'
        p = place.replace('臺', '台').replace('市', '巿')
        rows.append([p, str(Decimal(area) / 2), '0', '0', f'{(int(kg) + crop % 2) // 2:,}', '0', '0', '0'])
    rows.insert(4 if town else len(rows), ['合計'] + ['0'] * 7)
    return ''.join('<tr><td>' + '</td><td>'.join(row) + '</td></tr>' for row in rows).encode()


def normal_html(key):
    label, title, unit = m.NORMALS[key]
    attrs = f'data-location="台灣" data-item="{key}" data-tabletitle="{title}" data-tableunit="{unit}"'
    result = []
    with Path('inquiry/normal.csv').open(encoding='utf-8-sig') as f:
        for station, field, period, *values in csv.reader(f):
            if field != label:
                continue
            result.append(f'<tr {attrs}><th headers="loc">{station}</th>')
            attrs = ''
            result.extend(f'<td headers="m{i}">{v}</td>' for i, v in enumerate(values[:12]))
            result.append(f'<td headers="item">{values[12]}</td><td headers="period">{period}</td></tr>')
    return ''.join(result).encode()


@patch('builtins.print')
class WeeklyChecks(unittest.TestCase):
    def test_complete(self, _):
        with patch.object(m, 'download', side_effect=rice_html) as rice, \
             patch.object(m, 'fetch_normal', side_effect=normal_html):
            rows = m.audit()
        self.assertEqual(len(set(call.args[0] for call in rice.call_args_list)), 12)
        self.assertEqual([r[0] for r in rows], ['一致'] * 6)
        self.assertEqual([r[-1] for r in rows], [36, 526, 325, 325, 325, 325])

    def test_station_schema(self, _):
        original = normal_html('tx').decode()
        for old, new in [('1992~2020', '1991~2020'), ('攝氏度', '華氏度'), ('m1"', 'm0"'), ('新竹', '玉山')]:
            with self.subTest(old=old), patch.object(m, 'fetch_normal', return_value=original.replace(old, new).encode()):
                with self.assertRaises(ValueError):
                    m.normal('tx')

    def test_rice_schema(self, _):
        with patch.object(m, 'download', side_effect=lambda url: rice_html(url).replace('公斤'.encode(), '公噸'.encode())):
            with self.assertRaises(ValueError):
                m.rice('FARMRICEC')

    def test_differences_and_failures_are_isolated(self, _):
        def get(url):
            if 'desc_asc' in url:
                raise TimeoutError('private details')
            return rice_html(url).replace(b'>36,548,055<', b'>36,548,056<', 1)

        def station(key):
            if key == 'ws':
                raise OSError('private details')
            return normal_html(key).replace(b'>-0.5<', b'>-0.4<', 1)

        with patch.object(m, 'download', side_effect=get), patch.object(m, 'fetch_normal', side_effect=station):
            report = m.audit()
        self.assertNotIn('private details', str(report))
        self.assertEqual([r[0] for r in report], ['待複核'] * 3 + ['一致', '一致', '待複核'])
        self.assertEqual(report[0][3], '宜蘭縣')
        self.assertEqual(report[0][6] - report[0][5], 2)
        self.assertEqual(report[2][3], '玉山')
        self.assertEqual(report[2][5:], [Decimal('-0.5'), Decimal('-0.4')])

    def test_scheduled_scopes(self, _):
        with patch.object(m, 'audit', return_value=[['待複核', 'C11']]) as audit, \
             patch('check_age42.audit', side_effect=TimeoutError()), patch('farm42.verify'), \
             patch('check_power.audit', side_effect=TimeoutError()):
            for scope in ['data', 'links']:
                audit42.scheduled(scope)
            audit.assert_not_called()
            for scope in ['taiwan', 'all']:
                self.assertEqual(audit42.scheduled(scope)[-1], ['待複核', 'C11'])
            self.assertEqual(audit.call_count, 2)
