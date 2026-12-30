import json
from pathlib import Path
import unittest


def read(path):
    return json.loads(Path(path).read_text())


class CoordinateContract(unittest.TestCase):
    def test_axis_direction(self):
        guide = read('geo/coordinates.json')
        for layer in ('overlay-tw.json', 'overlay-world.json'):
            obj = read(layer)
            spec = next(g for g in guide['groups'] if layer in g['files'])
            self.assertEqual(obj['epsg'], spec['epsg'])
            self.assertEqual(obj['coordinates']['to_projected_xy'], [1, -1])
            self.assertEqual(obj['coordinates']['encoding'], guide['encoding'])
        example = guide['example']
        row = next(r for r in read('overlay-tw.json')['weather'] if r[0] == example['station'])
        self.assertEqual(row[-2:], example['stored'])
        x, y = row[-2:]
        self.assertEqual([x, -y], [301954,2770047])
        self.assertEqual([x, -y], example['EPSG:3826'])
        world = {r[0]: r[2][1] for r in read('geo/world.json')}
        self.assertLess(world['JPN'], 0)
        self.assertGreater(world['AUS'], 0)

    def test_county_ranking(self):
        rows = read('api/tables/C08.json')['rows']
        for path in Path('maps').glob('C08-*.html'):
            county = path.stem[4:]
            values = [(r[0][3:], int(r[3])/int(r[2])) for r in rows if r[0].startswith(county)]
            html = path.read_bytes()[:4096].decode('utf-8','ignore')
            self.assertIn('全區核對（'+str(len(values))+' 筆',html)
            for pick in (max,min):
                name,rate = pick(values,key=lambda r:r[1])
                self.assertIn(f'{name}{rate:.2%}',html)

    def test_station_page(self):
        from test_teacher_design import Entry, ROOT
        self.assertIn(ROOT+'geo/coordinates.html',Entry('index.html',2048).links)
        html=Path('geo/coordinates.html').read_text()
        spec=read('geo/coordinates.json')['example']
        for key in ('stored','EPSG:3826'):
            self.assertIn(str(spec[key]),html)
        self.assertIn(ROOT+'overlay-tw.json',Entry('geo/coordinates.html',2048).links)
