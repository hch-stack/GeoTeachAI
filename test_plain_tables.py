"""Offline checks on public evidence, including static readers that cannot run JavaScript."""
import re,unittest
from html import unescape,escape
from pathlib import Path
from core_build import read,base

class StaticEvidence(unittest.TestCase):
    def test_complete(self):
        routes=read('tables/cards.json')
        orig=read('api/cards.json')
        self.assertEqual(set(routes),set(orig)|{r[0] for r in read('core/search.json')})
        for k,c in orig.items():
            self.assertEqual(routes[k],c['url'])
            self.assertTrue(Path(c['url'].removeprefix(base)).is_file())
        for c in read('api/tables.json')['tables']:
            page=Path(routes[c['card']].removeprefix(base)).read_text()
            self.assertIn('<tbody>',page)
            self.assertEqual(page.split('<tbody>')[-1].split('</tbody>')[0].count('<tr>'),c['count'])
        for batch in read('core/index.json')['batches']:
            for c in read(batch['url'].removeprefix(base)):
                self.assertEqual(routes[c['id']],c['html'])
                page=Path(c['html'].removeprefix(base)).read_text()
                self.assertNotIn('<script',page)
                for url in [c['source'],c['csv'],c['json'],*c['charts'].values()]:
                    self.assertIn('href="'+escape(url)+'"',page)
                data=read(c['json'].removeprefix(base))
                rows=data if isinstance(data,list) else data['rows']
                actual=page.split('<tbody>')[-1].split('</tbody>')[0].splitlines()
                self.assertEqual(len(actual),len(rows))
                for line,r in zip(actual,rows):
                    values=list(r.values()) if isinstance(r,dict) else r
                    cells=unescape(line[8:-10]) if '&' not in line else None
                    expected='</td><td>'.join('缺值' if v is None or v=='' else str(v) for v in values)
                    if cells is None:
                        found=[unescape(x) for x in re.findall(r'<td>(.*?)</td>',line)]
                        cells='</td><td>'.join(found)
                    if c['group']=='world':cells=cells.split('</td><td>',1)[1]
                    self.assertEqual(cells,expected,c['id'])

    def test_discovery(self):
        home=Path('index.html').read_text()
        for p in ['tables/index.html','comparedata/index.html','comparedata/population.html']:
            self.assertIn(p,home)
        self.assertIn('1991–2020 年 5.85',home)
        self.assertEqual(len(read('comparedata/index.json')['towns']),368)
        for item in read('comparedata/index.json')['towns']:
            d=read(item['json'].removeprefix(base))
            self.assertEqual([r[0] for r in d['rows']],list(range(2018,2026)))
            self.assertIn(d['name'],Path(item['html'].removeprefix(base)).read_text())
        from library.data.cases.audit import audit
        audit()
