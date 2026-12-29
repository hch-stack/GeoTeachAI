import re
import unittest
import zipfile
from pathlib import Path


class GeographySkill(unittest.TestCase):
    def test_installable_files(self):
        root = Path('skills')
        with zipfile.ZipFile(root/'geoteachai.zip') as z:
            self.assertEqual(sorted(z.namelist()), ['geoteachai/SKILL.md','geoteachai/agents/openai.yaml'])
            for f in z.namelist():
                self.assertEqual(z.read(f),(root/f).read_bytes())
        text = (root/'geoteachai/SKILL.md').read_text()
        self.assertTrue(text.startswith('---\nname: geoteachai\ndescription: '))
        self.assertIn('地理資料',text.split('---')[1])
        for url in re.findall(r'https://hch-stack.github.io/GeoTeachAI/(\S*)',text):
            self.assertTrue(Path(url or 'index.html').exists(),url)
        for f in ['handoff.part','handoff.html']:
            self.assertIn('skills/geoteachai.zip',Path(f).read_text())
