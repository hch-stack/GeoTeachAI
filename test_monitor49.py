import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import monitor49 as m


class WorldBankMonitor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / 'sample.zip'
        self.output = self.root / 'result'
        self.baseline = self.root / 'baseline.json'
        self.csv = self.root / 'local.csv'
        self.packet = self.root / 'local.json'
        self.header = 'Country Name,Country Code,Indicator Name,Indicator Code,2022,2023,2024\n'
        self.rows = 'A,AAA,Value,X,1,,3\nB,BBB,Value,X,0,2,\n'
        self.source(self.rows)
        self.csv.write_text('economy,2022,2023\nAAA,1,\nBBB,0,2\n')
        self.packet.write_text(json.dumps(dict(
            id='WB-X', code='X', fields=['economy', '2022', '2023'], count=2,
            rows=[['AAA', '1', None], ['BBB', '0', '2']])))
        card = dict.fromkeys(m.FIELDS, 0)
        card.update(years=['2022', '2023'], economies=2, exact=3, blank=1, name_match=True,
                    csv_sha256=m.wb.sha(self.csv), json_sha256=m.wb.sha(self.packet))
        self.baseline.write_text(json.dumps(dict(
            date='2025-01-01', archive_sha256=m.wb.sha(self.archive),
            source=m.wb.SOURCE, member=m.MEMBER, cards={'WB-X': card})))
        self.enterContext(patch.object(m, 'EXPECTED', 1))
        self.enterContext(patch.multiple(m.wb, LABELS={'WB-X': {'en': 'Value'}},
                                        AUDIT=str(self.baseline), paths=lambda k: (self.csv, self.packet)))

    def source(self, rows):
        with ZipFile(self.archive, 'w') as z:
            z.writestr(m.MEMBER, self.header + rows)

    def check(self, code, status):
        originals = [m.wb.sha(p) for p in (self.baseline, self.csv, self.packet)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.run(self.output, self.archive), code)
        self.assertEqual(originals, [m.wb.sha(p) for p in (self.baseline, self.csv, self.packet)])
        report = json.loads((self.output / 'report.json').read_text(encoding='utf-8'))
        self.assertEqual(report['status'], status)
        return report

    def test_match_and_later(self):
        r = self.check(0, 'match')
        self.assertEqual(r['cards']['WB-X']['later'], [['AAA', '2024', '3']])
        self.assertEqual((r['later_cells'], r['review_ids']), (1, []))
        with self.assertRaises(FileExistsError):
            m.run(self.output, self.archive)

    def test_diffs_and_rename(self):
        self.source('A,AAA,New,X,1.00000000001,0,\nB,BBB,New,X,,5,\n')
        r = self.check(1, 'review')
        self.assertEqual(r['review_ids'], ['WB-X'])
        card = r['cards']['WB-X']
        self.assertEqual(card['name_candidate'], 'New')
        self.assertEqual(card['diff'], [
            ['precision', 'AAA', '2022', '1', '1.00000000001'],
            ['added', 'AAA', '2023', None, '0'],
            ['missing', 'BBB', '2022', '0', None],
            ['changed', 'BBB', '2023', '2', '5']])

    def test_missing_economy(self):
        self.source('A,AAA,Value,X,1,,3\n')
        r = self.check(1, 'review')
        self.assertEqual(r['totals']['absent'], 2)
        self.assertEqual(r['cards']['WB-X']['absent_economies'], ['BBB'])

    def test_archive_only(self):
        self.source(self.rows.replace(',,3', ',,4'))
        r = self.check(1, 'archive_review')
        self.assertEqual(r['review_ids'], [])

    def test_malformed_source(self):
        for i, rows in enumerate([self.rows * 2, 'A,AAA,Value,X,NaN,,\n', 'A,AAA,Value,X,1\n']):
            with self.subTest(i=i):
                self.output = self.root / str(i)
                self.source(rows)
                self.assertEqual(self.check(2, 'error')['phase'], 'compare')

    def test_local_drift(self):
        self.packet.write_text(self.packet.read_text() + ' ')
        self.assertEqual(self.check(2, 'error')['phase'], 'baseline')

    @patch('monitor49.download', side_effect=TimeoutError())
    def test_download_failure(self, fetch):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.run(self.output), 2)
        report = json.loads((self.output / 'report.json').read_text(encoding='utf-8'))
        self.assertEqual((report['phase'], report['error']), ('download', 'TimeoutError'))
        self.assertNotIn('cards', report)

    @patch('monitor49.build_opener')
    def test_fetch_and_size_check(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status, response.url = 200, m.MIRROR
        response.headers = {'Content-Length': '4'}
        response.read.side_effect = [b'ab', b'cd', b'', b'a', b'']
        path = self.root / 'download'
        self.assertEqual(m.download(path)['url'], m.MIRROR)
        self.assertEqual(path.read_bytes(), b'abcd')
        with self.assertRaises(ValueError):
            m.download(path)
        with self.assertRaises(ValueError):
            m.WorldBankRedirect().redirect_request(None, None, 301, '', {}, 'https://example.org/')
