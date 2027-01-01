"""Walk the published site like a no-script client. Test the contracts, not LLM behavior."""
from collections import Counter
from pathlib import Path
import unittest
from urllib.parse import urlsplit, parse_qs
from teaching_guide import SITE,load
from test_find43 import Reader

def read(url):
    assert url.startswith(SITE)
    return load(url[len(SITE):])

def menu(k):
    return load('quick/draw/'+k+'.json')

def cards():
    start=Path('quick/start.txt').read_text().splitlines()
    catalog=next(s.split()[-1] for s in start if s.endswith('/catalog.json'))
    for group,tree in read(catalog)['groups'].items():
        chunks=read(tree['index'])
        if tree.get('segmented'):
            chunks=[batch for section in chunks for batch in read(section['index'])]
        elif group=='world':
            chunks=[batch for topic in chunks for batch in read(topic['parts'])]
        for page in chunks:
            rows=read(page['index'])
            brief=read(page['mini'])
            assert len(brief)==len(rows)
            assert Path(page['mini'][len(SITE):]).stat().st_size<=4096
            for record,row in zip(brief,rows):
                assert record['id']==row['id'] and record['menu']==row['menu']
                assert record['title']==(row.get('title_zh') or row['title'])
                yield group,row

class Selection(unittest.TestCase):
    def test_entry(self):
        home=Path('index.html').read_bytes()
        start=SITE+'quick/start.txt'
        self.assertIn(start.encode(),home[:1024])
        self.assertIn(start,Reader('index.html').urls)
        self.assertIn(start,Reader('shelf/find.html').urls)
        self.assertIn(start,Path('llms.txt').read_text()[:350])
        self.assertEqual(start,load('quick/catalog.json')['start'])
        self.assertEqual(start,load('quick/index.json')['start'])
        short=Path('quick/start.txt').read_text()
        self.assertLess(len(short.encode()),8000)
        self.assertIn(SITE+'quick/catalog.json',short[:400])
        for line in short.splitlines():
            if SITE not in line:continue
            dest=line.split()[-1]
            self.assertTrue(dest.startswith(SITE),line)
            self.assertTrue(Path(urlsplit(dest[len(SITE):]).path or 'index.html').exists(),dest)

    def test_from_catalog(self):
        actual=set()
        counts=Counter()
        charts={x['url']:x['params'] for x in load('api/charts.json')}
        parts=set()
        for group,row in cards():
            k=row['id']
            self.assertNotIn(k,actual)
            actual.add(k)
            m=read(row['menu'])
            c=read(row['settings'])
            self.assertEqual((m['id'],m['group'],m['menu']),(k,group,c['browser']['menu']))
            self.assertEqual(m['check'],c['quality']['label'])
            self.assertEqual(m['proof'],c['quality']['proof'])
            self.assertIn(m['source'],c['sources'])
            self.assertEqual(m['csv'],c['csv'])
            self.assertEqual(m['period'],c['period'])
            self.assertEqual(m['chart'],row['chart'])
            self.assertEqual(m['default_url'],row['default_url'])
            self.assertEqual(m['default_url'],m['routes'].get(m['default']))
            self.assertEqual(m['count'],len(m['routes']))
            self.assertEqual(set(m['labels']),set(m['routes']))
            self.assertTrue(m['limit'] and m['guide'])
            counts['cards']+=bool(m['routes'])
            counts['routes']+=len(m['routes'])
            if m['quality'] in ('D','E'):
                self.assertFalse(m['csv'] or m['values'] or m['routes'] or m['default_url'])
            elif group!='world':
                urls=set(c['settings']['plots'].values())|{x['url'] for x in c['settings']['charts']}
                self.assertEqual(urls,set(m['routes'].values()))
                self.assertEqual(set(m['routes']),set(m['types']))
                self.assertEqual(set(m['methods']),set(m['types'].values()))
                if len(urls)!=1:self.assertIsNone(m['default_url'])
                for slot,url in m['routes'].items():
                    q=parse_qs(urlsplit(url).query)
                    self.assertEqual(q['id'],[k])
                    if 'plot' in q:self.assertEqual(q['plot'],[slot])
                    else:self.assertEqual(charts[url]['id'],k)
            if m['count']>16:
                rebuilt={}
                for page in m['parts']:
                    part=read(page['index'])
                    parts.add(page['index'])
                    self.assertEqual(part['id'],k)
                    self.assertLessEqual(len(part['routes']),12)
                    self.assertLessEqual(Path(page['index'][len(SITE):]).stat().st_size,6000)
                    self.assertFalse(rebuilt.keys()&part['routes'].keys())
                    rebuilt.update(part['routes'])
                    for slot in part['routes']:
                        self.assertEqual(part['labels'][slot],m['labels'][slot])
                self.assertEqual(rebuilt,m['routes'])
        self.assertEqual(actual,set(load('shelf/cards.json')))
        self.assertEqual(actual,{p.stem for p in Path('quick/draw').glob('*.json')})
        self.assertEqual(parts,{SITE+str(p) for p in Path('quick/parts').glob('*.json')})
        self.assertEqual(counts,{'cards':6563,'routes':37704})

    def test_semantic_cases(self):
        for k,slot,t in [('AGE2025','senior_pct','fixed'),('AGE2025','age65','symbol'),
                         ('TWA2023','net_moves','signed'),('TWPD2013','density','quantile'),
                         ('REGJPN','SP.POP.TOTL','line'),('NAT001','line','profile'),
                         ('WX-RSM00024959','wet_days','wet_days'),('WX-RSM00024959','climate','extremes'),
                         ('FARMRICET','v2','proportional'),('C49','v3','scatter')]:
            self.assertEqual(menu(k)['types'][slot],t)
        self.assertEqual(menu('TWA2025')['source_by_slot']['net_moves'],['https://data.gov.tw/dataset/77144'])
        self.assertEqual(len(menu('TWA2020')['source_by_slot']['births']),2)
        self.assertIn('county_links',menu('AGE2025'))
        self.assertNotIn('county_links',menu('TWMI202512'))
        self.assertNotIn('rain.2024',menu('WB-AG.LND.PRCP.MM')['routes'])
        for k in ('C60','G-WB5104','R3901','CASE-HERD','WB-EG.ELC.RNWX.KH','WB-FP.WPI.TOTL'):
            self.assertFalse(menu(k)['routes'])
