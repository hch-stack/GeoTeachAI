import unittest
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from boundary42 import ROOT, OUT, BASE, SITE, load, digest, units, catalog, svg, page


class AdministrativeBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load(OUT / "index.json")
        cls.features = load(OUT / "VNM.geojson")["features"]

    def test_inventory(self):
        areas = self.index["areas"]
        self.assertEqual(set(areas), set(load(ROOT/"api/regions.json")["adm0"]["areas"]))
        self.assertEqual(sum(a["count"] > 0 for a in areas.values()), 251)
        self.assertEqual(sum(a["count"] for a in areas.values()), 4596)
        for code, a in areas.items():
            if not a["count"]:
                self.assertEqual(a["status"], "no_adm1")
                self.assertNotIn("url", a)
                continue
            self.assertEqual(len(a["units"]), a["count"])
            self.assertEqual(a["url"], SITE+"geo/adm1/"+code+".geojson")
            self.assertIsNone(a["effective_date"])
        self.assertEqual(areas["VNM"]["status"], "pre_reform")
        self.assertEqual(areas["VNM"]["count"], 63)
        self.assertEqual(areas["TWN"]["count"], 21)

    def test_page_links_and_exceptions(self):
        class Links(HTMLParser):
            def handle_starttag(self, tag, attrs):
                target = dict(attrs).get("href") or dict(attrs).get("src")
                if target and not target.startswith(("https://", "#")):
                    links.append(target)
        links = []
        Links().feed((OUT/"index.html").read_text(encoding="utf8"))
        self.assertTrue(all((OUT/path).is_file() for path in links))
        self.assertEqual(sum("geo/adm1/" in path for path in links),251)
        areas = self.index["areas"]
        self.assertEqual(areas["PGA"]["zh"],"南沙群島")
        self.assertEqual(areas["TWN"]["county"]["features"],22)
        self.assertTrue(areas["USA"]["verify"]["url"].startswith("https://www.census.gov/"))

    def test_reform(self):
        v = self.index["VNM_2025"]
        self.assertEqual(v["sha256"], digest(OUT/"VNM.geojson"))
        self.assertEqual(v["url"], BASE+"VNM.geojson")
        self.assertEqual(v["license"], "CC BY 3.0 IGO")
        self.assertEqual(v["administration_start"], "2025-07-01")
        self.assertEqual(v["valid_from"], "2026-02-18")
        self.assertEqual(len(self.features), 34)
        rows = v["units"]
        old = [k for r in rows for k in r["before"]]
        self.assertEqual(len(set(old)), 63)
        self.assertEqual(len(old), 63)
        self.assertEqual(sum(len(r["before"])==1 for r in rows), 11)
        self.assertEqual(sum(r["city"] for r in rows), 6)
        self.assertEqual(rows[31]["before"], ["Hồ Chí Minh", "Bình Dương", "Bà Rịa - Vũng Tàu"])
        for i, f in enumerate(self.features,1):
            p = f["properties"]
            self.assertEqual(p["adm0_pcode"],"VNM")
            self.assertEqual(p[v["join"]],f"VNM.{i:03}")
            self.assertEqual(p["valid_from"],v["valid_from"])
            self.assertEqual(p["updated"],v["updated"])
            self.assertEqual(p["adm1_name"].removeprefix("TP. "),rows[i-1]["name"])
            for poly in f["geometry"]["coordinates"]:
                for ring in poly:
                    self.assertEqual(ring[0],ring[-1])
                    self.assertTrue(all(102<x<110 and 8<y<24 for x,y in ring))

    def test_published_files(self):
        rows = units(self.features)
        self.assertEqual(self.index, catalog(rows))
        self.assertEqual((OUT/"index.html").read_text(encoding="utf8"),page(self.index))
        for name,bw in [("VNM.svg",False),("VNM-bw.svg",True)]:
            s = (OUT/name).read_text(encoding="utf8")
            self.assertEqual(s,svg(self.features,rows,bw))
            self.assertIn("CC BY 3.0 IGO",s)
            root = ET.fromstring(s)
            paths = [p for p in root.iter() if p.tag.endswith("path") and p.get("id")]
            self.assertEqual([p.get("id") for p in paths],[r["pcode"] for r in rows])
            self.assertEqual({p.get("fill") for p in paths}=={"white"},bw)
