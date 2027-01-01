"""Check links, extrema, evidence and the optional teaching extract offline."""
import csv
import json
import unittest
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from test_find43 import Reader
from teaching_guide import SITE, load
from routes41 import LABELS
from quality import public


class Direct45(unittest.TestCase):
    def test_regional_extrema(self):
        for year in range(2018,2026):
            hub=Reader(f'shelf/local-{year}.html')
            for prefix,folder in [('AGE','ages'),('TWA','annual')]:
                key=prefix+str(year)
                data=load('library/data/'+folder+'/'+key+'.json')
                county_names=sorted(set(r['name'][:3] for r in data))
                self.assertEqual(len(county_names),22)
                plots=load('shelf/item/'+key+'.json')['settings']['plots']
                for m,u in plots.items():
                    path=f'shelf/range-{year}-{m}.html'
                    self.assertIn(SITE+path,hub.urls)
                    doc=Reader(path)
                    self.assertIn(LABELS[m],doc.visible)
                    self.assertIn(u,doc.urls)
                    self.assertEqual(len([v for v in doc.urls if '&county=' in v]),22)
                    for county in county_names:
                        self.assertIn(u+'&county='+county,doc.urls)
                        self.assertIn(SITE+f'explore/{year}-{county}.html',doc.urls)
                        local=[r for r in data if r['name'].startswith(county)]
                        values=sorted(r[m] for r in local)
                        line=doc.visible.split(county+'｜',1)[1].split('全部',1)[0]
                        for val in [values[0],values[-1]]:
                            self.assertIn(format(val,','),line)
                            for r in local:
                                if r[m]==val:self.assertIn(r['name'][3:],line)
                    if m in ('net_moves','move_out','move_in'):
                        self.assertIn('https://data.gov.tw/dataset/77144',doc.urls)
                        self.assertIn('未核對遷移欄位',doc.visible)
        self.assertIn('竹北市 1,199 人',Reader('shelf/range-2025-births.html').visible)
        self.assertIn('花蓮市 948 人',Reader('shelf/range-2023-deaths.html').visible)
        self.assertIn('西嶼鄉 47.52',Reader('shelf/range-2022-dependency_ratio.html').visible)

    def test_lessons(self):
        refs=load('lesson-links.json')
        rows=load('api/curriculum.json')['items']
        revised=[r for r in rows if r['selection'].get('needed')]
        self.assertEqual(len(revised),52)
        for r in revised:
            s=r['selection']
            self.assertEqual(refs[r['code']]['category'],'優先')
            self.assertTrue(s['references'] and s['caution'])
            doc=Reader(s['url'].removeprefix(SITE))
            for u in s['references']:
                public(u)
                self.assertIn(u,doc.urls)
            self.assertIn(s['needed'],doc.visible)
            self.assertEqual(s['primary'],s['resources'][0]['id'])
        self.assertTrue(all(k in Reader('shelf/find.html').urls for k in [SITE+'atlas45/',SITE+'lessons/']))
        atlas={r['svg'] for r in load('atlas45/index.json')}
        self.assertEqual(len(atlas),24)
        for lesson in rows:
            for r in lesson['selection']['resources']:
                if r.get('figure',{}).get('practice'):
                    atlas.discard(r['figure']['svg'].removeprefix(SITE))
        self.assertFalse(atlas)

    def test_reference_points(self):
        with Path('lessons/wals.csv').open(encoding='utf-8-sig') as f:
            rows={v['ID']:v for v in csv.DictReader(f)}
        self.assertEqual(set(rows),{'ami','mao','ata','pai'})
        self.assertEqual(float(rows['mao']['Latitude']),-40)
        for r in rows.values():
            self.assertEqual(r['Family'],'Austronesian')
            if r['Country_ID']=='TW':
                self.assertTrue(120<float(r['Longitude'])<122)
                self.assertTrue(22<float(r['Latitude'])<26)

    def test_task_and_county_totals(self):
        for lesson in load('api/curriculum.json')['items']:
            s=lesson['selection']
            if s['needed']:
                self.assertEqual(lesson['task'],s['activity'])
                self.assertEqual(lesson['practice'],s['needed'])
        for year in range(2018,2026):
            age=load(f'library/data/ages/AGE{year}.json')
            annual=load(f'library/data/annual/TWA{year}.json')
            for county in sorted({r['name'][:3] for r in age}):
                rows=[r for r in age if r['name'].startswith(county)]
                flow=[r for r in annual if r['name'].startswith(county)]
                dep=100*sum(r['age0_14']+r['age65'] for r in rows)/sum(r['age15_64'] for r in rows)
                total=sum(r['births'] for r in flow)
                doc=Reader(f'explore/{year}-{county}.html')
                self.assertIn(f'扶養比 {dep:.2f}',doc.visible)
                self.assertIn(f'全年出生登記 {total:,} 人',doc.visible)
