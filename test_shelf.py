"""Catalogue integrity, evidence boundaries and subnational drawing regressions."""
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from teaching_guide import load, SITE
from urllib.parse import urlsplit, unquote


class Shelf(unittest.TestCase):
    def test_registry(self):
        answers=load('answers/cards.json')
        index=load('shelf/index.json')
        cards=load('shelf/cards.json')
        q=load('guide/quality.json')
        self.assertEqual(answers.keys(),cards.keys())
        self.assertEqual(len(cards),sum(v['count'] for v in index['groups'].values()))
        self.assertIn(index['start'],Path('index.html').read_text()[:1800])
        self.assertEqual(SITE+'shelf/index.json',load('api/guide.json')['resources']['shelf'])
        maps=load('studio/maps.json')
        urls=set()
        counts=[0,0]
        for key,entry in cards.items():
            d=load(entry['url'].removeprefix(SITE))
            self.assertEqual((key,d['rows'],d['read']),(d['id'],answers[key]['rows'],answers[key]['url']))
            self.assertEqual(d['quality']['code'],q['cards'][key])
            self.assertEqual(d['quality']['proof'],q['evidence'].get(key))
            self.assertTrue(d['sources'] and d['recommend']['method'])
            if 'candidate' in d:
                self.assertFalse(d['candidate']['independent_verified'])
                self.assertNotIn(d['candidate']['url'],d['sources'])
            for v in d['recommend']['related']:
                self.assertNotEqual(key,v['id'])
                self.assertEqual(v['url'],cards[v['id']]['url'])
            settings=d['settings']
            counts[0]+=len(settings['plots'])
            counts[1]+=len(settings['charts'])
            for m in settings['maps']:
                urls.add(m['url'])
            for url in [d['read'],d['page'],d['fallback'],*d['ready'],*d['recommend']['layers'].values()]:
                self.assertTrue(url.startswith(SITE) and Path(unquote(urlsplit(url).path.removeprefix('/GeoTeachAI/'))).is_file(),url)
        self.assertEqual(counts,[index['counts']['core_plots'],len(load('api/charts.json'))])
        self.assertEqual(urls,{m['url'] for m in maps.values() if m['id'] in cards})
        for d in load('outlines/index.json')['cards'].values():
            self.assertTrue(Path(d['svg'].removeprefix(SITE)).is_file())

    def test_evidence(self):
        h=load('guide/registrations-2025.json')
        self.assertEqual(len(h['inputs']),12)
        self.assertEqual(h['totals'],{'births':107812,'deaths':200268})
        self.assertIn('未核對遷移',load('shelf/item/TWA2025.json')['quality']['proof']['scope'])
        self.assertEqual(load('shelf/item/AGE2025.json')['quality']['code'],'C')
        self.assertEqual(load('shelf/item/C60.json')['rows'],0)
        self.assertIn('長期平均',load('shelf/item/G-WB5104.json')['period'])
        self.assertIn('黑白',Path('shelf/start.txt').read_text())

    def test_local_paths(self):
        for year in range(2018,2026):
            cities=list(Path('explore').glob(f'{year}-*.html'))
            self.assertEqual(len(cities),22)
            for page in cities:
                content=page.read_text().split('<details>')[0]
                self.assertEqual(content.count('&amp;county='+page.stem[5:]),12)
                self.assertIn('出生與死亡',content)
                self.assertIn('戶籍遷移',content)
        env={}
        for name in ['chart','stat_plot','core_plot']:
            exec(Path(name+'.py').read_text(),env)
        geo=Path('geo/town.json').read_text()
        for group,key,county,metric,n in [('annual','TWA2025','臺南市','births',37),('ages','AGE2024','桃園市','senior_pct',13),
                                         ('ages','AGE2024','桃園市','age65',13),('annual','TWA2020','連江縣','net_moves',4)]:
            c=dict(id=key,group=group,title='',period=key[-4:],county=county,charts=[metric])
            data=load(f'library/data/{group}/{key}.json')
            svg=ET.fromstring(json.loads(env['core_chart'](c,data,metric,geo))[0])
            self.assertIn(county,svg.find('{*}text').text)
            paths=svg.findall('{*}path')
            self.assertEqual(len(paths),n)
            self.assertTrue(all(p[0].text.startswith(county) for p in paths))
            with self.assertRaises(AssertionError):
                env['core_chart'](dict(c,county='不存在'),data,metric,geo)

    def test_free_text_county_links(self):
        import subprocess
        js=Path('stats.js').read_text()
        fn=js[js.index('function countyRequest'):js.index('try{\n ;[catalog,index]')]
        script=fn+"""
const names={'臺南市安南區':{},'桃園市中壢區':{}}
const match=q=>countyRequest(q,names)
const assert=require('node:assert/strict')
const link=match('2025年臺南市各區出生登記人數分層設色圖')
assert.equal(link.mismatch,true)
const inputs=Object.fromEntries(Array.from({length:38},(_,i)=>['高雄市'+i,{}]))
const request='繪製2025年高雄市38個行政區出生登記人數分級'+'設色圖，只顯示高雄市各區，不顯示其他縣市。'
assert.equal(countyRequest(request,inputs).mismatch,true)
assert.equal(countyRequest(request.replace('38','37'),inputs),undefined)
assert.equal(countyRequest(request.replace('只顯示高雄市','只顯示臺南市'),inputs),undefined)
assert.equal(decodeURIComponent(link.href),'core.html?id=TWA2025&plot=births&county=臺南市')
assert.equal(match('2025年台南市各區出生登記人數分級符號圖').mismatch,false)
assert.equal(decodeURIComponent(match('桃園市各區2024年底高齡人口比例').href),'core.html?id=AGE2024&plot=senior_pct&county=桃園市')
for(const q of ['2025年臺南市各區出生率','2026年臺南市出生','2025年底臺南市出生','2024年臺南市2025年出生','2025年臺南市各區出生登記加河川','2025年南臺市死亡登記'])assert.equal(match(q),undefined)
"""
        subprocess.run(['node','-e',script],check=True)
        for y in range(2018,2026):
            for k in ('TWA','AGE'):
                self.assertIn('&county=',Path(f'answers/{k}{y}.txt').read_text())
                self.assertIn('&amp;county=',Path(f'tables/{k}{y}.html').read_text())
