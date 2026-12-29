"""Check the two entry paths without contacting any AI service."""
import csv
import html
import json
import unittest
from pathlib import Path


class TeacherMaps(unittest.TestCase):
    def test_teacher_questions(self):
        home = html.unescape(Path("index.html").read_text())
        handoff = Path("handoff.html").read_text()
        for card, year in zip("C49 C41 C42 C02 C29 C31 C40 C75 C105 C104".split(),
                              "2025 2017 2018 2022 2024 2024 2018 2022 2011 2024".split()):
            with self.subTest(card=card):
                packet = json.loads(Path(f"api/tables/{card}.json").read_text())
                with open(f"samples/{card}.csv", encoding="utf-8-sig", newline="") as f:
                    rows = csv.reader(f)
                    n = len(packet["fields"])
                    self.assertEqual(next(rows)[:n], packet["fields"])
                    self.assertEqual([r[:n] for r in rows], packet["rows"])
                self.assertIn(f'api/tables/{card}.json', handoff)
                route = next(r for r in packet["routes"] if r["params"]["chart"] == "map"
                             and r["params"]["year"] == year)
                self.assertEqual(route["params"]["id"], card)
                if card in ("C49", "C41", "C42"):
                    self.assertIn(route["url"], home)
                    self.assertIn(packet["source"][0], home)
                    if card != "C49":
                        self.assertEqual(route["params"]["scale"], "county")
