import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import draw


class Light(unittest.TestCase):
    def test_paths(self):
        files=list(Path('lite').glob('*.txt'))
        self.assertLessEqual(max(f.stat().st_size for f in files+[Path('ready.txt')]),32000)
        start=Path('ready.txt').read_text()
        topics=json.loads(Path('lite/index.json').read_text())
        self.assertEqual(len(topics),11)
        pages=[]
        for t in topics:
            self.assertIn(t['url'],start)
            pages.append(Path(t['url'].removeprefix(draw.BASE)).read_text())
        for k,d in json.loads(Path('api/cards.json').read_text()).items():
            if 'ready' not in d:
                self.assertIn(draw.BASE+'cards/'+k+'.txt',source_index())
                continue
            path=Path('lite/'+k+'.txt')
            self.assertEqual(sum(draw.BASE+str(path) in p for p in pages),1)
            text=path.read_text()
            p=json.loads(Path('api/ready/'+k+'.json').read_text())
            for value in [p['credit'],p['terms'],p['period'],p['limit'],*p['source'],'建議','留意']:
                self.assertIn(value,text)
            if p['rows']:
                self.assertEqual(text.splitlines()[-len(p['rows']):],[' | '.join(row) for row in p['rows']])
            extra=Path('lite/'+k+'-plots.txt')
            if extra.exists():
                self.assertIn(draw.BASE+str(extra),text)
                text+=extra.read_text()
            for r in p['routes']:
                self.assertIn(r['url'],text)
                if r['geo']:
                    self.assertIn(draw.BASE+('districts.json' if r['geo']=='districts' else 'geo/'+r['geo']+'.json'),text)

    def test_split(self):
        for k,num,geo in [('C49',1,'districts.json'),('C49',2,''),('C08',1,'geo/county.json'),('CL01',1,''),('FARM601T',1,'geo/town.json'),('C02',1,'geo/world.json')]:
            paths=[]
            def local(url,timeout):
                path=url.removeprefix(draw.BASE)
                paths.append(path)
                return io.BytesIO(Path(path).read_bytes())
            with patch.object(draw,'urlopen',local),contextlib.redirect_stdout(io.StringIO()):
                self.assertIn('<svg',draw.draw(k,num))
                self.assertEqual([p for p in paths if p.startswith('geo/') or p=='districts.json'],[geo] if geo else [])
                with self.assertRaises(ValueError):draw.draw(k,0)
        with self.assertRaises(ValueError):draw.verify(b'damaged','')

from functools import cache
@cache
def source_index():
    return '\n'.join(p.read_text() for p in Path('lite').glob('*-sources-*.txt'))
