import io,json,tempfile,unittest,zipfile
from unittest.mock import patch
from pathlib import Path
from spatial import world

class WorldTest(unittest.TestCase):
    def test_lineage(self):
        rows=json.loads(Path('review/second.json').read_text())
        self.assertEqual(sum('original_http' in r for r in rows.values()),37)
        for k,r in rows.items():
            self.assertTrue(r['checked'] and r['reason'] and r['origin_status'])
            self.assertFalse(r['independent_verified'])
            self.assertEqual(json.loads(Path('review',k+'.json').read_text())['origin_status'],r['origin_status'])
    def test_zip(self):
        with zipfile.ZipFile('spatial/bundle.zip') as z:
            for name in ['world.py','surface.py']:
                self.assertEqual(z.read(name),Path('spatial',name).read_bytes())
    def test_empty_or_reversed(self):
        for data in [[],[dict(t_age=12,b_age=5,map_id=1,source_id=2)]]:
            buf=io.BytesIO(json.dumps(dict(success=dict(v=2,license='CC-BY 4.0',data=data))).encode())
            with patch.object(world,'urlopen',return_value=buf),self.assertRaises(ValueError):
                world.geology(0,0)
    def test_failure(self):
        with tempfile.TemporaryDirectory() as d,patch.object(world,'geology',side_effect=ValueError('no record')):
            p=Path(d)/'sample'
            r=world.fetch(0,0,['geology'],p)
            self.assertEqual(r['errors'],{'geology':'no record'})
            self.assertFalse(r['results'])
            with self.assertRaises(FileExistsError):world.fetch(0,0,['geology'],p)
    def test_coords(self):
        for p in [(float('nan'),0),(180,0),(20,-91)]:
            with self.assertRaises(ValueError):world.geology(*p)
