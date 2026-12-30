"""Check published overlays offline using only the standard library."""
import ast
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent


def read(filename):
    return json.loads((ROOT / filename).read_text(encoding="utf-8"))


class GISOverlays(unittest.TestCase):
    def layer(self, layer, kind, size):
        data = read(f"gis/{layer}.geojson")
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertNotIn("crs", data)
        rows = data["features"]
        self.assertEqual(len(rows), size)
        for row in rows:
            self.assertEqual(row["type"], "Feature")
            self.assertEqual(row["geometry"]["type"], kind)
            coords = row["geometry"]["coordinates"]
            if kind == "Point":
                coords = [coords]
            else:
                self.assertGreaterEqual(len(set(map(tuple, coords))), 2)
                for a, b in zip(coords, coords[1:]):
                    self.assertLessEqual(abs(a[0] - b[0]), 180)
            for lon, lat in coords:
                if layer.startswith("tw-"):
                    self.assertTrue(116 < lon < 124 and 21 < lat < 27)
                else:
                    self.assertTrue(-180 <= lon <= 180 and -90 <= lat <= 90)
        return rows

    def test_taiwan_points(self):
        source = read("overlay-tw.json")
        locations = {}
        for key, count in (("rail", 246), ("weather", 620), ("places", 15)):
            rows = self.layer("tw-" + key, "Point", count)
            expected = [{"code": str(r[0]), "name": r[1],
                         **({"town": r[2]} if key == "places" else {})} for r in source[key]]
            self.assertEqual([r["properties"] for r in rows], expected)
            locations[key] = {r["properties"]["code"]: r["geometry"]["coordinates"] for r in rows}
            self.assertEqual(len(locations[key]), count)
        for _, x, y, code in read("api/T3903.json"):
            self.assertEqual(locations["rail"][code], [float(x), float(y)])
        expected = {s["id"]: [s["lon"], s["lat"]] for s in read("spatial/weather31.json")["sites"]}
        tree = ast.parse((ROOT / "overlay_prepare.py").read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "OTHER_CWA":
                expected.update({code: [x, y] for code, _, x, y in ast.literal_eval(node.value)})
        self.assertEqual(locations["weather"], expected)
        self.assertEqual(locations["weather"]["466920"], [121.514853, 25.037658])
        self.near(locations["places"]["1159151567"], 121.568333, 25.035833)

    def near(self, pair, lon, lat):
        self.assertAlmostEqual(pair[0], lon, delta=0.00001)
        self.assertAlmostEqual(pair[1], lat, delta=0.00001)

    def test_weather_csv(self):
        features = read("gis/tw-weather.geojson")["features"]
        self.assertNotIn(b"\r", (ROOT / "gis/tw-weather.csv").read_bytes())
        with (ROOT / "gis/tw-weather.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = csv.reader(f)
            self.assertEqual(next(rows), ["code", "name", "lon", "lat"])
            self.assertEqual([[code, name, float(x), float(y)] for code, name, x, y in rows],
                             [[r["properties"]["code"], r["properties"]["name"],
                               *r["geometry"]["coordinates"]] for r in features])

    def test_world_points(self):
        points = read("workshop/world.json")["points"]
        cities = read("overlay-world.json")["cities"]
        rows = self.layer("world-cities", "Point", 20)
        self.assertEqual({r["properties"]["code"] for r in rows}, set(cities))
        for row in rows:
            p = row["properties"]
            code = p["code"]
            name, x, y = points[code]
            self.assertEqual(p, dict(code=code, name=name, country=cities[code][1]))
            self.near(row["geometry"]["coordinates"], x*.36 - 180, 90 - y*.36)

    def test_rivers(self):
        for layer, size, field in (("tw-rivers", 2588, None), ("tw-streams", 3091, "name"),
                                   ("world-rivers", 821, "continent")):
            region, key = layer.split("-")
            paths = read(f"overlay-{region}.json")[key]
            groups = paths if field else {None: paths}
            expected = [(label, path) for label, group in groups.items() for path in group]
            rows = self.layer(layer, "LineString", size)
            self.assertEqual(len(expected), len(rows))
            for i, (row, (label, path)) in enumerate(zip(rows, expected), 1):
                self.assertEqual(row["properties"]["segment"], i)
                if field:
                    self.assertEqual(row["properties"][field], label)
                coords = row["geometry"]["coordinates"]
                self.assertEqual(len(coords), len(path))
                for (x, y), (lon, lat) in zip(path, coords):
                    self.assertLessEqual(y * lat, 0)
                    if region == "world":
                        self.assertGreaterEqual(x * lon, 0)

    def test_parallels(self):
        world = self.layer("world-latitude", "LineString", 7)
        self.assertEqual({r["properties"]["latitude"] for r in world}, {0, 23.5, -23.5, 45, -45, 65, -65})
        for row in world:
            self.assertEqual(row["geometry"]["coordinates"],
                             [[i, row["properties"]["latitude"]] for i in range(-180, 181)])
        tw, = self.layer("tw-latitude", "LineString", 1)
        self.assertEqual(tw["geometry"]["coordinates"], [[i/100, 23.5] for i in range(11700, 12251, 5)])
