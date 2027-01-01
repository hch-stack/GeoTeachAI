"""Offline regression checks for the WDI negative electricity review."""
import json
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

import energy49 as energy


class EnergyReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(energy.OUT.read_text(encoding='utf-8'))

    def test_local_values_and_signs(self):
        data = energy.snapshot()
        seen = set()
        errors = []
        for case in self.doc['cases']:
            key = (case['economy'], case['year'])
            self.assertNotIn(key, seen)
            seen.add(key)
            raw = [Decimal(case['wdi'][c]) for c in energy.CODES]
            self.assertEqual(raw, [data[c][key] for c in energy.CODES])
            errors.append(energy.check_negative(raw))
            self.assertEqual(Decimal(case['error_pp']), errors[-1])
        for code in [energy.KH, energy.SHARE]:
            self.assertEqual(seen, {k for k, v in data[code].items() if v is not None and v < 0})
        self.assertEqual((len(seen), len({e for e, y in seen})), (129, 64))
        self.assertEqual(max(errors), Decimal('1.98e-14'))
        self.assertEqual(Counter(y for _, y in seen), self.doc['local']['by_year'])

    def test_eurostat_amounts_and_shares(self):
        counts = Counter()
        both = []
        for x in self.doc['cases']:
            eu = x['eurostat']
            counts[eu['status']] += 1
            if eu['status'] == 'outside':
                self.assertNotIn('GWh', eu)
                continue
            vals = [eu['GWh'][k] for k in energy.FUELS]
            if None in vals:
                self.assertEqual(eu['status'], 'missing')
                continue
            t, r, h, p = map(Decimal, vals)
            self.assertEqual(r - h - p, Decimal(eu['residual_GWh']))
            wdi = x['wdi']
            exact = (r - h - p) * 1000000 == Decimal(wdi[energy.KH])
            self.assertEqual('exact' if exact else 'different', eu['status'])
            err = max(abs(r * 100 / t - Decimal(wdi[energy.TOTAL])),
                      abs((h + p) * 100 / t - Decimal(wdi[energy.HYDRO])))
            self.assertEqual(Decimal(eu['max_share_error_pp']), err)
            self.assertEqual(eu['shares_match'], err <= Decimal('1e-12'))
            if exact and eu['shares_match']:
                both.append((x['economy'], x['year']))
        self.assertEqual(counts, dict(exact=16, different=10, outside=99, missing=4))
        self.assertEqual(counts, self.doc['eurostat']['counts'])
        self.assertIn(('DEU', '1990'), both)
        self.assertNotIn(('SVK', '1995'), both)
        self.assertEqual(len(both), 15)
        self.assertEqual(len(both), self.doc['eurostat']['amount_and_shares_match'])

    def test_jsonstat_index_and_zero_vs_missing(self):
        axes = dict(freq=['A'], nrg_bal=['GEP'], siec=energy.FUELS, unit=['GWH'],
                    geo=['BE', 'DE'], time=['1990', '1995'])
        d = dict(id=list(axes), size=[len(a) for a in axes.values()],
                 dimension={k: {'category': {'index': {v: i for i, v in enumerate(a)}}}
                            for k, a in axes.items()},
                 value={'2': 100, '6': 30, '10': 30, '14': 5})
        raw = {energy.KH: '-5000000', energy.TOTAL: '30', energy.HYDRO: '35'}
        def match():
            return energy.match_eurostat(d, 'DE', '1990', raw)
        self.assertTrue(match()['shares_match'])
        self.assertEqual(match()['status'], 'exact')
        d['value']['14'] = 0
        self.assertEqual(match()['status'], 'different')
        del d['value']['14']
        self.assertEqual(match()['status'], 'missing')
        d['status'] = {'14': 'b'}
        with self.assertRaises(ValueError):
            match()

    def test_missing_or_contradictory_evidence(self):
        for vals in [(-1, None, 4, 5), (-1, -1, 4, 3), (-1, -2, 4, 5), (0, -1, 4, 5)]:
            with self.assertRaises(ValueError):
                energy.check_negative(vals)

    def test_preserve_hold(self):
        baseline = json.loads(Path(energy.wb.AUDIT).read_text())
        self.assertEqual(self.doc['wdi']['sha256'], baseline['archive_sha256'])
        for notes in self.doc['wdi']['matching_notes'].values():
            self.assertEqual(notes[energy.KH], [])
        self.assertFalse(self.doc['upstream_cause_confirmed'])
        self.assertEqual(self.doc['decision'], '暫緩製圖')
        self.assertEqual(energy.wb.recommendations()[self.doc['id']]['method'], 'review')
