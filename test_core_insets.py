"""Coverage, projection and legend checks for core Taiwan maps."""
import json
from pathlib import Path
import re
import unittest
from xml.etree.ElementTree import fromstring

from print_svg import print_svg


class CoreInsets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = {}
        for source in ('chart', 'stat_plot', 'core_plot'):
            exec(Path(source + '.py').read_text(), cls.env)
        cls.geo = Path('geo/town.json').read_text()
        cls.towns = json.loads(cls.geo)

    def draw(self, group, key, metric, county=None):
        card = dict(id=key, title='', group=group, period=key[-4:], charts=[metric])
        if county:
            card['county'] = county
        rows = json.loads(Path(f'library/data/{group}/{key}.json').read_text())
        return json.loads(self.env['core_chart'](card, rows, metric, self.geo))

    def test_separate_insets_and_mainland(self):
        svg, note = self.draw('ages', 'AGE2025', 'senior_pct')
        self.assertIn('位置已移動，各圖比例尺不同', note)
        islands = ['連江縣', '金門縣', '澎湖縣']
        for version in (svg, print_svg(svg)):
            parsed = fromstring(version)
            self.assertIn('離島附圖（各圖比例尺不同）', version)
            paths = parsed.findall('{*}path')
            names = [path[0].text.split()[0] for path in paths]
            self.assertCountEqual(names, [t[1] for t in self.towns])
            self.assertEqual(len(paths), 368)
            # Every ring stays in its own frame; no second copy on the main map.
            for name, path in zip(names, paths):
                county = name[:3]
                points = re.findall(r'([0-9.-]+),([0-9.-]+)', path.get('d'))
                xs, ys = zip(*((float(x), float(y)) for x, y in points))
                if county in islands:
                    top = 92 + 162 * islands.index(county)
                    self.assertTrue(731 <= min(xs) <= max(xs) <= 963)
                    self.assertTrue(top <= min(ys) <= max(ys) < top + 130)
                else:
                    self.assertTrue(0 < min(xs) <= max(xs) < 731)
                    self.assertTrue(80 < min(ys) <= max(ys) < 600)

    def test_same_legend_and_classification(self):
        for group, key, metric, method, unit in (
            ('taiwan', 'TWPD2024', 'density', 'quantile', ' 人／平方公里'),
            ('ages', 'AGE2025', 'dependency_ratio', 'quantile', ' 人'),
            ('annual', 'TWA2025', 'net_moves', 'signed', ' 人'),
            ('annual', 'TWA2025', 'natural_change', 'signed', ' 人'),
        ):
            with self.subTest(metric=metric):
                svg, note = self.draw(group, key, metric)
                self.assertIn('各圖比例尺不同', note)
                data = json.loads(Path(f'library/data/{group}/{key}.json').read_text())
                values = {r['name']: r[metric] for r in data}
                body = self.env['cartography'](self.towns, values, method, unit=unit)[0]
                original = fromstring(self.env['svg'](body, 730))
                updated = fromstring(svg)
                def compare(root):
                    return ([(p[0].text, p.get('fill')) for p in root.findall('{*}path')],
                            [(k.get('fill'), k.get('x')) for k in root.findall('{*}rect[@data-part="legend"]')])
                self.assertEqual(compare(updated), compare(original))

    def test_county_and_symbol_positions(self):
        for county, count in [('金門縣', 6), ('澎湖縣', 6), ('連江縣', 4), ('臺中市', 29)]:
            svg, note = self.draw('ages', 'AGE2025', 'senior_pct', county)
            self.assertNotIn('附圖', svg + note)
            paths = fromstring(svg).findall('{*}path')
            self.assertEqual(len(paths), count)
            self.assertTrue(all(p[0].text.startswith(county) for p in paths))
        svg, note = self.draw('annual', 'TWA2025', 'births')
        self.assertNotIn('附圖', svg + note)
        self.assertIn('保留臺澎金馬的相對位置', note)
        self.assertEqual(len(fromstring(svg).findall('{*}path')), 368)
