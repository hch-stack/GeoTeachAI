"""Regression checks for the static short-card path and shared figure inventory."""
from pathlib import Path
import json
import unittest
from urllib.parse import urlsplit,unquote
from xml.etree import ElementTree
from teaching_guide import SITE, load

def local(url):
    assert url.startswith(SITE), url
    return Path(unquote(urlsplit(url[len(SITE):]).path))

class Lite(unittest.TestCase):
    def test_read_paths(self):
        visited=set()
        ids=set()
        total=0
        def read(url):
            p=local(url)
            self.assertNotIn(p,visited)
            visited.add(p)
            self.assertLessEqual(p.stat().st_size,2048,p)
            d=load(p)
            self.assertEqual(d['id'],k)
            return d
        def options(row):
            pairs=dict(row.get('options',{}))
            for lo,hi,url in row.get('pages',[]):
                batch=options(read(url))
                self.assertEqual([lo,hi],[next(iter(batch)),next(reversed(batch))])
                self.assertFalse(pairs.keys() & batch.keys())
                pairs.update(batch)
            return pairs
        for f in Path('quick/draw').glob('*.json'):
            raw=f.read_bytes()
            m=json.loads(raw)
            k=m['id']
            self.assertEqual(k,f.stem)
            ids.add(k)
            total+=len(m['routes'])
            if len(raw)<=2048:
                self.assertNotIn('lite',m)
                continue
            self.assertIn(m['lite'].encode(),raw[:256])
            row=read(m['lite'])
            for key in ['title','unit','period','settings','quality','check','csv','menu','restrictions']:
                self.assertEqual(m[key],row[key],(k,key))
            self.assertEqual(row['source'],m['sources'] if m['group']=='annual' else m['source'])
            if m.get('proof'):
                for a in (('date','scope') if 'scope' in m['proof'] else m['proof'].keys()):
                    self.assertEqual(row['proof'][a],m['proof'][a],(k,a))
            self.assertEqual(options(row),{s:[m['labels'][s],url] for s,url in m['routes'].items()},k)
            self.assertTrue(local(m['settings']).is_file())
        self.assertEqual((len(ids),total),(7717,37704))
        self.assertEqual(visited,set(Path('quick/lite').glob('*.json')))

    def test_gallery(self):
        items=load('gallery/index.json')['items']
        refs=set()
        assets=set()
        html=Path('gallery/index.html').read_text()
        self.assertEqual(html.count('<article '),len(items))
        for r in items:
            self.assertEqual(r,load('gallery/item/'+r['id']+'.json'))
            refs.update(r.get('course_refs',[]))
            self.assertTrue(r['source'] and r['limit'],r['id'])
            for key in ['svg','bw','practice']:
                if key in r:
                    p=local(r[key])
                    self.assertNotIn(p,assets)
                    assets.add(p)
                    self.assertIn('../'+str(p),html)
                    self.assertTrue(ElementTree.parse(p).getroot().tag.endswith('svg'),p)
            for url in [*r.values(),*r.get('admin1',{}).values()]:
                if isinstance(url,str) and url.startswith(SITE):
                    self.assertTrue(local(url).exists(),url)
        self.assertEqual(assets,{p for p in Path('.').rglob('*.svg') if str(p) not in (
            'logo.svg','world.svg','preview-C49.svg','preview-CL16.svg','preview-FARMRICEC.svg')})
        self.assertEqual((len(items),len(assets),len(refs),sum('course_refs' in r for r in items)),(781,944,173,110))
        self.assertEqual(sum(len(r.get('course_refs',[])) for r in items),353)
        self.assertEqual(sum('practice' in r for r in items),32)
        for p in Path('gallery').rglob('*'):
            if p.is_file() and p.name not in ('index.json','index.html'):
                self.assertLessEqual(p.stat().st_size,2048,p)
            if p.suffix=='.txt':
                for line in p.read_text().splitlines():
                    if SITE in line:self.assertTrue(local(line.split()[-1]).exists(),line)
        def walk(path):
            hits=set()
            for line in path.read_text().splitlines():
                if SITE not in line:continue
                target=local(line.split()[-1])
                if target.parent==Path('gallery/item'):hits.add(target.stem)
                if target.parent==Path('gallery') and target.suffix=='.txt':hits.update(walk(target))
            return hits
        self.assertEqual(walk(Path('gallery/start.txt')),{r['id'] for r in items})
        self.assertEqual(walk(Path('gallery/lessons.txt')),{r['id'] for r in items if 'course_refs' in r})

    def test_scales(self):
        self.assertIn('gallery/start.txt',Path('index.html').read_bytes()[:4096].decode(errors='ignore'))
        self.assertIn('gallery/item/map-JPN.json',Path('boundary42/index.html').read_bytes()[:4096].decode(errors='ignore'))
        jp=load('gallery/item/map-JPN.json')['admin1']
        self.assertIn('1:10m',jp['notice'])
        self.assertEqual(jp['status'],'reference_only')
        self.assertEqual(len(load(local(jp['url']))['features']),47)
        self.assertIn('無村里界',load('gallery/item/map-town-67000360.json')['limit'])
        self.assertIn('東帝汶',load('gallery/item/map-sea.json')['coverage'])
        self.assertIn('176 筆空白',load('gallery/item/map-plates.json')['limit'])
        self.assertIn('2026-02-18',load('gallery/item/vn-outline.json')['limit'])
        self.assertIn('未核對遷移',load('quick/lite/TWA2025.json')['proof']['scope'])

    def test_curriculum_fit(self):
        from collections import Counter
        from html import escape
        import unicodedata
        figures={r['id']:r for r in load('gallery/index.json')['items']}
        reviews=load('curriculum_fit.json')
        codes={l['code']:l for l in load('api/lessons.json')['items']}
        self.assertEqual(len(reviews),280)
        self.assertEqual(codes.keys(),reviews.keys())
        counts=Counter()
        for code,record in reviews.items():
            key=unicodedata.normalize('NFKC',code).replace('地','G-')
            html=Path(f'lessons/{key}.html').read_text()
            p=Path(f'api/lessons/{key}.json')
            self.assertIn(b'"figure_fit"',p.read_bytes()[:1024])
            fit=load(p)['figure_fit']
            self.assertTrue(record['reason'] and record['reason']==fit['reason'])
            self.assertIn(escape(record['reason']),html)
            ids=record['direct']+record['related']
            self.assertEqual(len(set(ids)),len(ids))
            self.assertEqual(set(ids),{k for k,v in figures.items() if code in v.get('course_refs',[])})
            self.assertEqual(set(record['direct']),{k for k,v in figures.items() if code in v.get('direct_refs',[])})
            short=Path(f'gallery/lesson-{key}.txt').read_text()
            for role in ('direct','related'):
                self.assertEqual([v['id'] for v in fit[role]],record[role])
                for v in fit[role]:
                    self.assertIn(v['svg'],html)
                    self.assertEqual(v['svg'],figures[v['id']]['svg'])
                    self.assertIn(v['details'],short)
            counts['direct' if record['direct'] else 'related' if record['related'] else 'gap']+=1
        self.assertEqual(counts,dict(direct=48,related=125,gap=107))
        climate=[v for v in figures.values() if v['group']=='climate' and v['id'].startswith('CL')]
        self.assertEqual(len(climate),64)
        for f in climate:
            self.assertIn('估計月雨量',local(f['svg']).read_text())
            self.assertIn('平均日量',f['limit'])
            self.assertIn('估計月雨量',f['limit'])
        self.assertNotIn('地Ba-Ⅴ-4',figures['atlas45-CL48'].get('course_refs',[]))
        self.assertIn('地Ba-Ⅴ-4',figures['nature42-africa']['course_refs'])

    def test_reader_paths(self):
        from map_finder import GUIDES
        for page in ['map-finder/index.txt','answers/index.txt','START.md']:
            first=Path(page).read_bytes()[:2048]
            for entry in GUIDES:
                url=entry.split()[-1]
                self.assertIn(url.encode(),first,page)
                self.assertTrue(local(url).is_file())
