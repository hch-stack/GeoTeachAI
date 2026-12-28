"""Offline release tests, including fallback bytes and machine navigation."""
import unittest
from pathlib import Path
import hashlib
import check_core
from core_build import read,base

class CoreRelease(unittest.TestCase):
    def test_backup_and_routes(self):
        check_core.check(False)
    def test_ai_discovery(self):
        def local(url):
            self.assertTrue(url.startswith(base+'core/'))
            return read(url[len(base):])
        seen=set()
        for g in read('core/guide.json')['topics']:
            for theme in local(g['url']):
                manifest=local(theme['url'])
                groups=[manifest] if isinstance(manifest,list) else [local(b['url']) for b in manifest['batches']]
                for batch in groups:
                    for c in batch:
                        self.assertEqual(c['theme'],theme['name'])
                        self.assertNotIn(c['id'],seen)
                        seen.add(c['id'])
                        for field in ('csv','json'):
                            folder='spatial' if c['group'] in ('nature','climate','baseline','weather','weatherplus') else 'data'
                            path=Path('library')/folder/c['group']/(c['id']+'.'+field)
                            self.assertEqual(c[field],base+path.as_posix())
                            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),c['sha256'][field])
                        if c['group']=='world':
                            self.assertEqual(c['economies'],base+'library/data/world/economies.json')
                            self.assertTrue(Path('library/data/world/economies.json').is_file())
                        if c['group'] in ('taiwan','annual'):
                            self.assertEqual(c['count'],368)
                            if c['id'].startswith('TWMI'):self.assertIn('net_moves',c['charts'])
                            if c['id'].startswith('TWVS'):self.assertIn('natural_change',c['charts'])
        self.assertEqual(seen,{r[0] for r in read('core/search.json')})
        self.assertFalse(seen & set(read('api/cards.json')))
        self.assertIn('core/guide.json',Path('read.html').read_text())

    def test_extension_integrity(self):
        from library.data.annual.test_annual import test_annual
        test_annual(None)
        cards={c['id']:c for batch in read('core/index.json')['batches']
               if batch['group'] in ('regions','baseline','climate','annual')
               for c in read(batch['url'][len(base):])}
        for c in cards.values():
            if c['group']=='baseline':
                paired=cards[c['paired_id']]
                self.assertEqual(paired['group'],'climate')
                for a,b in ((c,paired),(paired,c)):
                    self.assertEqual((a['paired_page'],a['paired_json']),(b['page'],b['json']))
                    old,new=[read(item['json'][len(base):]) for item in (a,b)]
                    for key in ('station','lat','lon','fields'):
                        self.assertEqual(old[key],new[key])
                    self.assertEqual([r[0] for r in old['rows']],list(range(1,13)))
                    self.assertTrue(all(27<=r[2]<=30 for r in old['rows']))
            if c['group']=='regions':
                table=read(c['json'][len(base):])
                self.assertEqual([r[0] for r in table['rows']],list(range(1990,2025)))
                self.assertEqual(set(c['charts']),set(table['fields'][1:]))
            if c['group']=='annual':
                self.assertIn('https://data.gov.tw/dataset/77144',c['sources'])
                self.assertEqual(set(c['charts']),{'births','deaths','move_in','move_out','net_moves','natural_change'})

    def test_population_thresholds(self):
        from library.data.ages.test_ages import test_ages
        from xml.etree import ElementTree as ET
        import json
        test_ages()
        scope={}
        for file in ('chart','stat_plot','core_plot'):
            exec(Path(file+'.py').read_text(),scope)
        geo=Path('geo/town.json').read_text()
        for year in range(2018,2026):
            rows=read('library/data/ages/AGE'+str(year)+'.json')
            c=dict(id='AGE'+str(year),title='',group='ages',period=str(year),charts=['senior_pct'])
            svg,_=json.loads(scope['core_chart'](c,rows,'senior_pct',geo))
            colors={node[0].text.split()[0]:node.get('fill') for node in ET.fromstring(svg).findall('{*}path') if len(node)}
            self.assertEqual(len(colors),368)
            for r in rows:
                rank=sum(r['age65']*100>=cut*r['population'] for cut in (10,15,20,25))
                self.assertEqual(colors[r['name']],['#e2f4ee','#9edccd','#53baae','#1c8387','#084b5e'][rank])
        shapes=read('geo/town.json')[:7]
        vals=dict(zip([s[1] for s in shapes],[-100,-99,-1,0,1,99,100]))
        svg=scope['cartography'](shapes,vals,'signed',unit=' 人')[0]
        self.assertEqual([e.get('fill') for e in ET.fromstring('<svg>'+svg+'</svg>').findall('path')],
                         ['#914609','#edb461','#edb461','#f7f5ed','#78c7cd','#78c7cd','#14537b'])

    def test_observations(self):
        import calendar
        for c in read('library/spatial/weather/index.json')+read('library/spatial/weatherplus/index.json'):
            d=read('library/spatial/'+c['json'])
            for m,p,w,hi,lo,n in d['rows']:
                self.assertTrue(0<=w<=calendar.monthrange(2000,m)[1] and w<=p and hi>=lo)
                self.assertEqual(n,len(set(d['years'][str(m)])))
                self.assertTrue(27<=n<=30)
        for part in read('core/index.json')['batches']:
            if part['group']!='baseline':continue
            for c in read(part['url'][len(base):]):
                a,b=[read(c[k][len(base):])['rows'] for k in ('json','paired_json')]
                self.assertEqual(c['comparison']['rows'],[[m,x,y,round(y-x,2),n,q] for (m,x,n),(_,y,q) in zip(a,b)])
