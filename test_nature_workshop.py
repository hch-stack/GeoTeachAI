import unittest,math,json
from pathlib import Path
from xml.etree import ElementTree as ET
from test_blank_workshop import read,options
from workshop.sheet import sheet

def load(k):
    m=read('nature')[k]
    data={**read(m['base']),**m}
    if k=='currents':data['flow']=read('observations')
    else:data['paths'].update(read(k))
    return data

class Nature(unittest.TestCase):
    def test_public_links(self):
        guide=Path('workshop/guide.txt').read_text()
        evidence=read('nature-sources')
        for k,count in zip(['tw_ranges','tw_rivers','landforms','plates','currents'],[5,11,14,10,10]):
            m=load(k)
            self.assertEqual(len(m['points']),count)
            self.assertIn('blank.html?region='+k+'&draw=random',guide)
            for code,(name,x,y) in m['points'].items():
                self.assertIn(code+'='+name,guide)
                self.assertTrue(0<x<m['w'] and 0<y<m['h'])
                self.assertEqual(evidence[k][code]['name'],name)
                if m['base']=='world':
                    lon,lat=evidence[k][code]['lonlat']
                    self.assertAlmostEqual(x,(lon+180)*1000/360,delta=.006)
                    self.assertAlmostEqual(y,(90-lat)*1000/360,delta=.006)
    def test_forms(self):
        for k in read('nature'):
            m=load(k)
            q=options(k,m)
            with self.assertRaises(ValueError):sheet(m,dict(q,layers=['coast']))
            for layout in ['side','inline','map']:
                for n in [3,5,len(m['points'])]:
                    orders=[]
                    for form in 'AB':
                        r=dict(q,n=n,layout=layout,form=form)
                        quiz=sheet(m,r)
                        key=sheet(m,dict(r,mode='key',style='color'))
                        blank=sheet(m,dict(r,mode='blank'))
                        self.assertEqual(quiz['placed'],key['placed'])
                        self.assertEqual(quiz['order'],key['order'])
                        orders.append(quiz['order'])
                        for i in quiz['order']:
                            text='>'+m['points'][i][0]+'<'
                            self.assertIn(text,key['svg'])
                            for v in quiz,blank:self.assertNotIn(text,v['svg'])
                        if n==5:ET.fromstring(quiz['svg'])
                    self.assertNotEqual(*orders)
                    self.assertEqual(len(set.intersection(*map(set,orders))),max(0,2*n-len(q['pool'])))
    def test_geography(self):
        src=read('nature-sources')
        x,y=src['tw_rivers']['touqian']['lonlat']
        self.assertTrue(120.9<x<121.1 and 24.75<y<24.9)
        self.assertTrue(src['tw_rivers']['zhuoshui']['lonlat'][1]>23.7)
        pairs={f['properties']['PlateA']+'-'+f['properties']['PlateB'] for f in json.loads(Path('spatial/plates.geojson').read_text())['features']}
        for f in src['plates'].values():self.assertIn(f['sourceKey'],pairs)
        for k,o in read('observations').items():
            self.assertEqual([o['lon'],o['lat']],src['currents'][k]['lonlat'])
            self.assertGreater(o['n'],0)
            self.assertTrue(o['url'].startswith('https://erddap.aoml.noaa.gov/'))
            bearing=math.degrees(math.atan2(o['u'],o['v']))%360
            self.assertTrue(0<bearing<360)
            if k=='kuroshio':self.assertTrue(0<bearing<45)
            if k=='north_eq':self.assertTrue(260<bearing<280)
