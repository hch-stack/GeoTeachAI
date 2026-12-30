import json
import unittest
from pathlib import Path
from xml.etree.ElementTree import fromstring
from workshop.world8 import WDI, draw_world

class WorldInquiry(unittest.TestCase):
    def test_all_prints(self):
        world, relief = [json.loads(Path('workshop/'+f+'.json').read_text()) for f in ('world','landforms')]
        for topic,(card,title,year,note) in WDI.items():
            table = Path('samples/'+card+'.csv').read_text()
            for form in 'AB':
                for style in ('color','bw'):
                    for mode in ('blank','quiz','key'):
                        root = fromstring(draw_world(topic,world,relief,table,form,mode,style))
                        text = ''.join(root.itertext())
                        self.assertIn(year+' 年',text)
                        self.assertIn(title,text)
                        self.assertEqual(len(root.findall('.//{*}circle')),0 if mode=='blank' else 3)
                        self.assertEqual(note in text,mode=='key')
                        if mode=='key':
                            self.assertIn('孟買' if form=='A' else '布宜諾斯艾利斯',text)
            with self.assertRaises(ValueError):
                draw_world(topic,world,relief,table.replace(','+year+',',',1900,',1),'A','key','bw')
