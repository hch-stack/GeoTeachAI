"""Regressions for the downloadable classroom maps and the monochrome print copy."""
import json
import unittest
from xml.etree.ElementTree import fromstring

from print_svg import print_svg
from test_overlay import read, scope


class MapPreview(unittest.TestCase):
    def draw(self, layers=()):
        params = dict(scale='county', mode='intensity', unit='百分點', layers=list(layers))
        rows = [['縣市', '高齡人口占比差額（2025 年減 2018 年）'],
                ['臺北市', '0'], ['高雄市', '-0.1'], ['連江縣', '1.25']]
        result = scope['teacher_map'](dict(params=params, credit='測試'), rows,
                                      read('geo/county'), read('overlay-tw') if layers else None)
        return json.loads(result)

    def test_missing_is_distinct_from_zero(self):
        svg, note, values = self.draw()
        self.assertEqual(len(values), 3)
        self.assertIn('缺資料 19 區', note)
        for image, missing in [(svg, '#d7dddd'), (print_svg(svg), 'url(#gt-up-')]:
            root = fromstring(image)
            title = root.find('.//{*}text[@data-part="title"]').text
            self.assertIn('2025 年減 2018 年', title)
            self.assertIn('百分點', title)
            colors = {p.find('{*}title').text: p.get('fill') for p in root.findall('{*}path')}
            self.assertTrue(colors['金門縣 缺資料'].startswith(missing))
            self.assertNotEqual(colors['臺北市 0百分點'], colors['金門縣 缺資料'])
            self.assertIn('離島附圖（各圖比例尺不同）', image)
            self.assertIn('缺資料 19 區，不計為零', image)

    def test_no_displaced_islands_with_layers(self):
        svg, note, values = self.draw(['latitude'])
        self.assertIn('虛線為北緯', svg)
        self.assertNotIn('離島附圖', svg)
        self.assertNotIn('位置已移動', note)
        self.assertEqual(values, self.draw()[2])
