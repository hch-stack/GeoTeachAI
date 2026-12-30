"""Check the published GeoJSON with Python's standard library."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent


def polygons(geometry):
    coords = geometry["coordinates"]
    return [coords] if geometry["type"] == "Polygon" else coords


def inside(ring, x, y):
    crossings = 0
    for (a, b), (c, d) in zip(ring, ring[1:]):
        if (b > y) != (d > y) and x < a + (y - b) * (c - a) / (d - b):
            crossings += 1
    return crossings % 2


def owners(features, x, y):
    return {code for code, geometry in features.items()
            for shell, *holes in polygons(geometry)
            if inside(shell, x, y) and not any(inside(h, x, y) for h in holes)}


class Boundaries(unittest.TestCase):
    def test_boundaries(self):
        for layer, count, shells, holes, taipei in [
            ("town", 368, 1034, 2, "63000050"),
            ("county", 22, 695, 2, "63000"),
            ("world", 242, 1620, 12, "TWN"),
        ]:
            with self.subTest(layer=layer):
                source = json.loads((ROOT / "geo" / f"{layer}.json").read_text(encoding="utf-8"))
                data = json.loads((ROOT / "gis" / f"{layer}.geojson").read_text(encoding="utf-8"))
                self.assertEqual(data["type"], "FeatureCollection")
                self.assertNotIn("crs", data)
                self.assertEqual([f["properties"] for f in data["features"]],
                                 [dict(code=row[0], name=row[1]) for row in source])
                features = {}
                outer = inner = 0
                for f in data["features"]:
                    self.assertEqual(f["type"], "Feature")
                    geom = f["geometry"]
                    features[f["properties"]["code"]] = geom
                    self.assertIn(geom["type"], ("Polygon", "MultiPolygon"))
                    self.assertTrue(geom["coordinates"])
                    for poly in polygons(geom):
                        self.assertTrue(poly)
                        outer += 1
                        inner += len(poly) - 1
                        for index, ring in enumerate(poly):
                            self.assertGreaterEqual(len(ring), 4)
                            self.assertEqual(ring[0], ring[-1])
                            area = 0
                            for (x, y), (a, b) in zip(ring, ring[1:]):
                                self.assertTrue(-180 <= x <= 180 and -90 <= y <= 90)
                                self.assertLess(abs(a - x), 6)  # includes the polar cap
                                area += x * b - y * a
                            self.assertGreater(area if index == 0 else -area, 0)
                self.assertEqual((len(features), outer, inner), (count, shells, holes))
                self.assertEqual(owners(features, 121.51485, 25.03765), {taipei})
                if layer == "world":
                    self.assertEqual(owners(features, 27.48, -29.31), {"LSO"})
                    self.assertEqual(owners(features, 133, -25), {"AUS"})
                    self.assertEqual(owners(features, 139.7, 35.7), {"JPN"})
                    for code in ("FJI", "RUS"):
                        longitudes = {x for p in polygons(features[code]) for x, y in p[0]}
                        self.assertTrue({-180, 180} <= longitudes)


if __name__ == "__main__":
    unittest.main()
