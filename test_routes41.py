"""Check all static branches starting at the short routing page."""
import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit, parse_qs, unquote
from teaching_guide import SITE
from related41 import links


class Routes(unittest.TestCase):
    def test_reachability(self):
        first = SITE + 'shelf/routes.txt'
        self.assertIn(first, Path('index.html').read_bytes()[:2048].decode(errors='ignore'))
        seen = set()
        pending = {first}
        bases = set()
        while pending:
            address = pending.pop()
            seen.add(address)
            path = Path(address.removeprefix(SITE))
            for url in re.findall(r'https://[^\s]+',path.read_text()):
                if not url.startswith(SITE):
                    continue
                target = urlsplit(url.removeprefix(SITE))
                file = Path(unquote(target.path))
                self.assertTrue(file.is_file(),url)
                if file.suffix=='.txt' and file.name!='start.txt' and url not in seen:
                    pending.add(url)
                if file.name=='blank.html':
                    params = parse_qs(target.query)
                    self.assertEqual(params['title'],['0'])
                    self.assertEqual(params['grid'],['0'])
                    bases.add(params['base'][0])
                if file.name=='core.html':
                    params=parse_qs(target.query)
                    card=json.loads(Path('shelf/item/'+params['id'][0]+'.json').read_text())
                    self.assertIn(params['plot'][0],card['settings']['plots'])
        self.assertIn('JPN',bases)
        self.assertIn('town-65000090',bases)
        self.assertEqual(seen,{SITE+str(f) for f in Path('shelf/local').glob('*.txt')}|
                         {SITE+'shelf/'+k+'.txt' for k in ('routes','alternatives','people','world','countries','blank','climate','crops')})
        groups=json.loads(Path('outlines/index.json').read_text())['groups']
        self.assertEqual(bases,{k for g in ['town','county','taiwan','country','region'] for k in groups[g]})

    def test_related(self):
        for record in json.loads(Path('stock41/index.json').read_text()):
            card=json.loads(Path('shelf/item/'+record['id']+'.json').read_text())
            self.assertIn(record,card['editions'])
        for key,refs in links().items():
            self.assertEqual(json.loads(Path('shelf/item/'+key+'.json').read_text())['recommend']['references'],refs)

    def test_tropic(self):
        for file in ['tropic.svg','tropic-bw.svg']:
            svg=ET.parse('stock41/'+file)
            self.assertEqual(len(svg.findall('.//*[@data-code]')),22)
            self.assertIn(',602.46H',svg.find('.//*[@id="tropic"]').get('d'))
            self.assertIn(file,Path('shelf/blank.txt').read_text())
