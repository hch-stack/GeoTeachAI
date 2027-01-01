import json
import unittest
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

import chart
import geoteach
from print_svg import print_svg
from stock41 import OUT, check_license, source_for


def packet(key):
    return geoteach.load_packet(key, Path(f"api/ready/{key}.json").read_bytes())


class Stock41(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads((OUT / "index.json").read_text())
        cls.page = (OUT / "index.html").read_text()

    def test_catalog(self):
        self.assertTrue(40 <= len(self.records) <= 80)
        self.assertLessEqual(sum(p.stat().st_size for p in OUT.iterdir()), 20_000_000)
        self.assertTrue({"C02", "C08", "CL01", "CL16", "FARMRICEC"} <= {r["id"] for r in self.records})
        self.assertEqual(len({r["url"] for r in self.records}), len(self.records))
        names = set()
        for r in self.records:
            self.assertEqual(set(r), {"id", "title", "url", "svg", "bw", "source"})
            self.assertIn(escape(r["title"]), self.page)
            for field in ("url", "source"):
                self.assertIn('href="' + escape(r[field]) + '"', self.page)
            for field in ("svg", "bw"):
                name = r[field].removeprefix(geoteach.SITE + "stock41/")
                self.assertNotIn(name, names)
                self.assertIn(f'download href="{name}"', self.page)
                names.add(name)
        self.assertTrue(names.isdisjoint({"plates.svg", "plates-bw.svg"}))
        self.assertEqual(names | {"tropic.svg","tropic-bw.svg","plates.svg", "plates-bw.svg"}, {p.name for p in OUT.glob("*.svg")})

    def test_rendering_and_sources(self):
        # Compare to the current web renderer independently of the generated CLI.
        for key in sorted({r["id"] for r in self.records}):
            p = packet(key)
            check_license(p)
            routes = {r["url"]: r for r in p["routes"]}
            for r in (i for i in self.records if i["id"] == key):
                with self.subTest(title=r["title"]):
                    route = routes[r["url"]]
                    self.assertEqual(r["title"], route["title"])
                    self.assertIn(r["source"], p["source"])
                    geo = route["geo"]
                    shapes = p["boundaries"][geo]["shapes"] if geo else {}
                    rendered = json.loads(chart.render(route, "", shapes, p["rows"]))[0]
                    svg, bw = (Path(r[k].removeprefix(geoteach.SITE)).read_text() for k in ("svg", "bw"))
                    root = ET.fromstring(svg)
                    desc = root.findtext("{*}desc")
                    for value in [r["source"], p["credit"], p["terms"]]:
                        self.assertIn(value, desc)
                    self.assertEqual(svg.replace("<desc>" + escape(desc) + "</desc>", ""), rendered)
                    self.assertEqual(bw, print_svg(svg))
                    self.assertNotEqual(svg, bw)
                    mono = ET.fromstring(bw)
                    for elem in mono.iter():
                        for attr in ("fill", "stroke"):
                            v = elem.get(attr, "")
                            if v.startswith("#"):
                                self.assertRegex(v, r"^#(?:([0-9a-f])\1\1|([0-9a-f]{2})\2\2)$")
                            if v.startswith("url(#"):
                                self.assertIsNotNone(mono.find(f'.//*[@id="{v[5:-1]}"]'))
                    for tree in (root, mono):
                        legend = " ".join(t.text for t in tree.findall('.//*[@data-part="legend"]') if t.text)
                        for unit in route["units"]["display"].split("、"):
                            self.assertIn(unit, legend)
                        if key == "C02":
                            self.assertIn("未配對", legend)
                        if key.startswith("FARM"):
                            self.assertIn("斜線未列" if tree is mono else "灰色未列", legend)
                    if route["params"]["chart"] == "climate":
                        self.check_climate(p, r, root)

    def check_climate(self, p, r, root):
        query = parse_qs(urlsplit(r["source"]).query)
        place = parse_qs(urlsplit(r["url"]).query)["place"][0]
        rows = sorted([row for row in p["rows"] if row[0] == place], key=lambda row: int(row[3]))
        bars = root.findall(".//{*}rect/{*}title")
        self.assertEqual(len(rows), 12)
        self.assertEqual(len(bars), 12)
        for row, bar, days in zip(rows, bars, [31, 28.24, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]):
            self.assertEqual(float(query["longitude"][0]), float(row[1]))
            self.assertEqual(float(query["latitude"][0]), float(row[2]))
            self.assertEqual(bar.text, f"{float(row[4])} °C / {float(row[5]) * days:.2f} mm")

    def test_pacific_map(self):
        meta = json.loads((OUT / "plates.json").read_text())
        self.assertEqual(meta["annual"], {"2020":121, "2021":157, "2022":127, "2023":147, "2024":99})
        self.assertEqual(meta["events"], 651)
        self.assertIn("ODC-By 1.0", meta["layers"]["plates"]["credit"])
        for key in ("quakes", "land"):
            self.assertIn("公眾領域", meta["layers"][key]["credit"])
        for filename in ("plates.json", "plates.svg", "plates-bw.svg"):
            self.assertIn('href="' + filename + '"', self.page)
        quakes = json.loads(Path("spatial/quakes.geojson").read_text())["features"]
        plates = json.loads(Path("spatial/plates.geojson").read_text())["features"]
        self.assertEqual(len(plates), 241)
        self.assertEqual(len({q["properties"]["id"] for q in quakes}), 651)
        for key in ("svg", "bw"):
            root = ET.parse(meta[key].removeprefix(geoteach.SITE)).getroot()
            dots = root.findall('.//*[@id="events"]/{*}circle')
            self.assertEqual(len(dots), len(quakes))
            for symbol, quake in zip(dots, quakes):
                lon, lat = quake["geometry"]["coordinates"]
                event = quake["properties"]
                self.assertIn(event["id"], symbol.findtext("{*}title"))
                self.assertGreaterEqual(event["mag"], 6)
                self.assertAlmostEqual(float(symbol.get("cx")), 80 + 4*(lon if lon >= 0 else lon+360), delta=.001)
                self.assertAlmostEqual(float(symbol.get("cy")), 510 - 4*lat, delta=.001)
            # The source splits at ±180°. The two copies must meet at x=800.
            segments = root.find('.//*[@id="plates"]').get("d").split("M")[1:]
            self.assertEqual(len(segments), 235)
            left, right = set(), set()
            for part in segments:
                coords = [tuple(map(float, pair.split(","))) for pair in part.split()]
                self.assertTrue(all(abs(a[0]-b[0]) < 720 for a, b in zip(coords, coords[1:])))
                left.update(y for x,y in coords if x == 720)
                right.update(y for x,y in coords if x == -720)
            self.assertTrue(left)
            self.assertEqual(left, right)
            uses = [u for u in root.findall(".//{*}use") if u.get("{http://www.w3.org/1999/xlink}href") == "#plates"]
            self.assertEqual([int(u.get("x")) for u in uses], [80, 1520])
            if key == "bw":
                for elem in root.iter():
                    for attr in ("fill", "stroke"):
                        color = elem.get(attr, "")
                        if color.startswith("#"):
                            self.assertRegex(color, r"^#(?:([0-9a-f])\1\1|([0-9a-f]{2})\2\2)$")

    def test_refuse_unverified_inputs(self):
        p = packet("CL01")
        for bad in (dict(terms=""), dict(access="live"), dict(credit="")):
            with self.assertRaises(ValueError):
                check_license(dict(p, **bad))
        with self.assertRaises(ValueError):
            source_for(dict(p, rows=[]), p["routes"][0])
        with self.assertRaises(ValueError):
            source_for(dict(p, source=[]), p["routes"][0])


if __name__ == "__main__":
    unittest.main()
