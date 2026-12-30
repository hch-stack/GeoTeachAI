import unittest
from itertools import combinations
from html import unescape
import re
from studio_catalog import read, OUT, ROOT, SITE

class StudioRoutes(unittest.TestCase):
    def test_complete_combinations(self):
        self.assertIn(ROOT+'mix.html',open_home())
        visited=set()
        queue=['mix.html']
        seen=[]
        while queue:
            name=queue.pop()
            if name in visited:continue
            visited.add(name)
            body=(OUT/name).read_text()
            for href in re.findall(r'href="([^"]+)"',body):
                url=unescape(href)
                if url.startswith(ROOT+'mix-'):queue.append(url[len(ROOT):])
                if url.startswith(SITE+'studio.html?map='):seen.append(url)
        expected=[r['url']+('&layers='+','.join(c) if c else '')
                  for r in read('studio/maps').values()
                  for n in range(len(r['layers'])+1) for c in combinations(r['layers'],n)]
        self.assertCountEqual(seen,expected)

def open_home():
    return (OUT.parent/'index.html').read_text()
