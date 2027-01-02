"""The lookup rule must survive static reads, truncation and offline skill installs."""
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from source_policy import POLICY, SHORT


class SourcePolicy(unittest.TestCase):
    def test_home_without_scripts(self):
        raw=Path('index.html').read_bytes()
        self.assertIn('站內不足'.encode(),raw[:1024])
        self.assertIn('主動搜尋政府'.encode(),raw[:3072])
        self.assertIn(POLICY,raw.decode())
        self.assertIn(b'geo/coordinates.html',raw[:2048])

    def test_standalone_readers(self):
        for name in ['api/guide','index','quick/catalog','quick/index','investigate/index','official/finder','read/index']:
            with self.subTest(name=name):
                self.assertEqual(json.loads(Path(name+'.json').read_bytes())['external_source_policy'],POLICY)
        for name in ['START.md','start.txt','llms.txt','answers/index.txt','quick/start.txt','ai.html',
                     'read.html','official/start.html','handoff.html','skills/geoteachai/SKILL.md']:
            self.assertIn(POLICY,Path(name).read_text(),name)
        for name in ['browse.js','core.js','workshop/ui.js','workshop/exam.js','spatial/index.html','quick/principles.txt','digest/index.html',
                     'map-finder/index.txt','shelf/start.txt','investigate/start.txt']:
            self.assertIn(SHORT,Path(name).read_text(),name)
        with ZipFile('skills/geoteachai.zip') as z:
            self.assertIn(POLICY,z.read('geoteachai/SKILL.md').decode())

    def test_handoff(self):
        text=Path('handoff.html').read_text()
        for id_ in ['agentPrompt','geoSettings','sourcePolicy']:
            self.assertIn(POLICY,text.split(f'id="{id_}"',1)[1].split('</',1)[0])
        for name in ['handoff.js','multi37.js','fast-copy.js']:
            self.assertIn('sourcePolicy',Path(name).read_text())
        for text in ['讀不到不代表未收錄','原始網址','同源轉載','經使用者同意','確認再分析',
                     '不能連網','不編造','勿傳送個資']:
            self.assertIn(text,POLICY)
