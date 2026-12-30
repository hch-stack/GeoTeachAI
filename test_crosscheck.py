import os
import unittest
from official import crosscheck as c


class SourceChecks(unittest.TestCase):
    def test_separate_evidence(self):
        saved = c.read('official/crosscheck.json')
        us = saved['us']
        self.assertEqual(us['sources'], [c.CENSUS, c.METHOD, c.DA])
        self.assertTrue(us['independent_estimate'])
        self.assertFalse(us['independent_second_enumeration'])
        self.assertEqual(us['census'] - us['estimate']['middle'], -1151719)
        self.assertLess(us['estimate']['low'], us['census'])
        self.assertGreater(us['estimate']['high'], us['census'])
        pes = saved['us_survey']
        self.assertFalse(pes['comparable_resident_total'])
        self.assertFalse(pes['significant'])
        self.assertEqual(pes['net_coverage_error_percent'], -0.24)
        self.assertEqual(pes['standard_error_percentage_points'], 0.25)
        tw = c.taiwan()
        self.assertFalse(tw['independent_estimate'])
        self.assertFalse(tw['live_county_csv'])
        self.assertEqual(tw['checks'], saved['taiwan']['checks'])
        self.assertEqual(sum(t['matched_values'] for t in tw['checks']), 176)

    def test_fail_closed(self):
        rows = c.read('library/data/ages/AGE2025.json')
        for altered in (rows[:-1], [rows[1], *rows[1:]], [dict(rows[0],population=0), *rows[1:]]):
            with self.assertRaises(ValueError):
                c.aggregate(altered,'2025')
        with self.assertRaises(ValueError):
            c.aggregate(rows,'2024')
        with self.assertRaises(ValueError):
            c.us(b'apportionment population 331,449,281', b'', b'')
        with self.assertRaises(ValueError):
            c.survey(b'net coverage error of -0.24%')
        annual = '比率,扶養比,老化指數\n114年/ 臺中市,10.00,20.00\n'
        dec = annual.splitlines()[1].replace('年/', '年 12月/')
        expected = {'臺中市':['10.00','20.00']}
        c.check_csv((annual+dec).encode(),114,expected)
        for bad in [annual, annual+dec.replace('20.00','20.01'),annual+dec+'\n'+dec]:
            with self.assertRaises(ValueError):
                c.check_csv(bad.encode(),114,expected)

    @unittest.skipUnless(os.environ.get('GEOTEACH_CROSSCHECK_LIVE') == '1', '選用官方網路複核')
    def test_live(self):
        saved = c.read('official/crosscheck.json')
        self.assertEqual(c.us(c.download(c.CENSUS),c.download(c.METHOD),c.download(c.DA)), saved['us'])
        self.assertEqual(c.survey(c.download(c.PES)), saved['us_survey'])
        self.assertEqual(c.taiwan(c.download), saved['taiwan'])
