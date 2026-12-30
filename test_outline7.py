"""No external geometry dependencies required by CI."""
from test_blank_workshop import read, options, sheet
from xml.etree.ElementTree import fromstring
import json, unittest
from pathlib import Path

class Outlines(unittest.TestCase):
    def test_town_registry(self):
        maps = read('extra7')
        regions = {k[5:] for k in maps if k.startswith('town_')}
        counties = {k:name for k,name,*_ in json.loads(Path('geo/county.json').read_text())}
        self.assertEqual(regions,set(counties))
        expected = {k:n for k,n,*_ in json.loads(Path('geo/town.json').read_text())}
        actual = {k:counties[c]+n for c in regions for k,(n,*_) in maps['town_'+c]['points'].items()}
        self.assertEqual(actual,expected)
        world = maps['countries']['points']
        self.assertEqual(len(world),121)
        self.assertLessEqual(world.keys(),{k for k,*_ in json.loads(Path('geo/world.json').read_text())})
        self.assertEqual(world['JPN'][0],'日本')
        self.assertEqual(world['TWN'][0],'臺灣')

    def test_print_and_answers(self):
        for k,m in read('extra7').items():
            data=read(k)
            self.assertEqual({x:y for x,y in data.items() if x!='paths'},m)
            for _,x,y in m['points'].values():
                self.assertTrue(0<x<m['w'] and 0<y<m['h'])
            self.assertTrue(data['paths']['borders'])
            n=min(12,len(m['points']))
            q=dict(options(k,m),n=n)
            if len(q['pool'])>12:
                with self.assertRaises(ValueError):sheet(data,dict(q,n=13))
            for style in ('bw','color'):
                orders=[]
                for form in 'AB':
                    outputs=[sheet(data,dict(q,mode=mode,form=form,style=style)) for mode in ['key','quiz','blank']]
                    key,quiz,blank=outputs
                    orders.append(set(key['order']))
                    for obj in outputs:
                        fromstring(obj['svg'])
                        self.assertEqual(obj['placed'],key['placed'])
                        self.assertNotIn('主要城市定位',obj['svg'])
                    for i in key['order']:
                        answer='>'+m['points'][i][0]+'<'
                        self.assertIn(answer,key['svg'])
                        self.assertNotIn(answer,quiz['svg']+blank['svg'])
                self.assertEqual(len(orders[0]&orders[1]),max(0,2*n-len(q['pool'])))
