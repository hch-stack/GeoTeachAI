"""Check the standalone atlas against the paired station CSVs."""
import csv
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import atlas45

NS = '{http://www.w3.org/2000/svg}'


class Atlas45Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads((atlas45.OUT / 'index.json').read_bytes())

    def test_coverage_and_links(self):
        expected = {f'CL{n:02}' for n in (29, 30, 33, 34, *range(37, 57))}
        self.assertEqual(len(self.records), 24)
        self.assertEqual({r['ids'][0] for r in self.records}, expected)
        page = (atlas45.OUT / 'index.html').read_text(encoding='utf-8')
        for href in re.findall('href="([^"]+)"', page):
            if not href.startswith('#'):
                self.assertTrue((atlas45.OUT / href).exists(), href)
        for r in self.records:
            for kind in ('svg', 'bw', 'practice'):
                self.assertIn(Path(r[kind]).name, page)

    def test_plot_values_and_practice(self):
        for r in self.records:
            code, = r['ids']
            with (atlas45.ROOT / 'samples' / (code+'.csv')).open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 24)
            self.assertEqual(rows[0]['原始來源'].split(), r['urls'])
            for kind in ('svg', 'bw', 'practice'):
                raw = (atlas45.ROOT / r[kind]).read_text(encoding='utf-8')
                chart = ET.fromstring(raw)
                self.assertEqual(json.loads(chart.findtext(NS+'metadata'))['urls'], r['urls'])
                for label in [r['question'], r['period'], r['source'], r['limit'], '°C', 'mm', *r['places']]:
                    self.assertIn(label, raw)
                self.assertEqual(r['answer'] in raw, kind != 'practice')
                if kind != 'svg':
                    for rgb in re.findall('#([0-9a-f]{6})', raw):
                        self.assertEqual(rgb, rgb[:2]*3)
                bars = [e for e in chart.iter(NS+'rect') if e.get('width') == '26']
                points = list(chart.iter(NS+'circle'))
                self.assertEqual((len(bars), len(points)), (24, 24))
                labels = list(chart.iter(NS+'text'))
                top = max(int(e.text) for e in labels if e.get('x') == '74' and 405 <= float(e.get('y')) <= 571)
                base = min(int(e.text) for e in labels if e.get('x') == '74' and 162 <= float(e.get('y')) <= 328)
                for row, bar, point in zip(rows, bars, points):
                    days = [31, 28.24, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][int(row['月'])-1]
                    amount = float(row['平均每日降水毫米']) * days
                    self.assertAlmostEqual(float(bar.get('height')), 160 * amount / top, places=3)
                    self.assertAlmostEqual(float(point.get('cy')), 162+160*(40-float(row['二公尺均溫攝氏']))/(40-base), places=3)

    def test_invalid_packets(self):
        for index, value in ((1, '90'), (3, '2'), (4, '-999'), (5, '-1')):
            packet = json.loads((atlas45.ROOT / 'api/ready/CL39.json').read_bytes())
            packet['rows'][0][index] = value
            with self.assertRaises(ValueError):
                atlas45.series(packet)
        packet['rows'].pop(0)
        with self.assertRaises(ValueError):
            atlas45.series(packet)

    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(atlas45, 'OUT', Path(folder)):
            self.assertEqual(atlas45.build(), self.records)
            self.assertEqual(len(list(Path(folder).glob('*.svg'))), 72)
            for file in Path(folder).iterdir():
                self.assertEqual(file.read_bytes(), (atlas45.ROOT / 'atlas45' / file.name).read_bytes())


if __name__ == '__main__':
    unittest.main()
