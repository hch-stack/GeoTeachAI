from collections import Counter
from pathlib import Path
import unittest
from map_finder import GUIDE, read, base


class MapFinder(unittest.TestCase):
    def test_short_reader(self):
        guide = Path('map-finder/index.txt').read_text()
        self.assertIn(GUIDE,Path('index.html').read_text()[:4096])
        for path in ('match/index.txt','answers/index.txt'):
            self.assertIn(GUIDE,Path(path).read_text()[:1024])
        files = list(Path('map-finder').glob('*.txt'))
        found = Counter()
        for f in files:
            self.assertLessEqual(f.stat().st_size,24000)
            if f.stem=='index':
                continue
            self.assertIn(base+str(f),guide)
            for line in f.read_text().splitlines():
                if line.startswith(base):
                    found[line]+=1
                if line.startswith('原值與來源 '+base):
                    self.assertTrue(Path(line.split()[1].removeprefix(base)).exists())
        expected = [r['url'] for r in read('api/stat-all.json').values()]
        for batch in read('core/index.json')['batches']:
            if batch['group']=='ages':
                for card in read(batch['url'].removeprefix(base)):
                    expected.extend(card['charts'].values())
        self.assertEqual(found,Counter(expected))

    def test_exact_areas(self):
        guide = Path('map-finder/index.txt').read_text()
        options = {}
        for row in guide.splitlines():
            if ' 結尾 ' in row:
                name,areas=row.split(' 結尾 ')
                prefix=name.split()[-1]
                for area in areas.split(','):
                    options[prefix+area]=True
        stats=read('api/stat-all.json')
        self.assertEqual(set(options),{k for k,r in stats.items() if r['kind']!='contour'})
        for r in stats.values():
            if r['kind']=='contour':
                self.assertIn(r['url'],guide)
                self.assertIn(', '.join(map(str,r['box'])),guide)
