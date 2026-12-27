import calendar,json,unittest
from pathlib import Path
from weather31 import month

class WeatherArchive(unittest.TestCase):
    def test_archives(self):
        for fn,n,mcount in [('weather31',451,1353),('weather31-taipei',42,3185)]:
            data=json.loads(Path('spatial',fn+'.json').read_bytes())
            self.assertEqual(len(data['sites']),n)
            self.assertEqual(sum(len(s['months']) for s in data['sites']),mcount)
            for s in data['sites']:
                v={}
                for m in s['months']:
                    key=m['month']
                    vals=m['daily_mm']
                    self.assertEqual(len(vals),calendar.monthrange(*map(int,key.split('-')))[1])
                    self.assertEqual(m['days'],len(vals)-vals.count(None))
                    self.assertEqual(m['total_mm'],None if None in vals else round(sum(vals),2))
                    self.assertNotIn(key,v)
                    v[key]=m['total_mm']
                for y,value in s.get('annual_mm',{}).items():
                    vals=[v.get(f'{y}-{m:02d}') for m in range(1,13)]
                    self.assertEqual(value,None if None in vals else round(sum(vals),2))
    def test_trace(self):
        for symbol in ('T','X','--',None):
            self.assertIsNone(month('2024-02',[0]*28+[symbol])['total_mm'])
    def test_examples(self):
        s=json.loads(Path('spatial/weather31.json').read_bytes())['sites']
        self.assertEqual([m['total_mm'] for m in next(a for a in s if a['id']=='C0A520')['months']],[173,206,56])
        a=json.loads(Path('spatial/weather31-taipei.json').read_bytes())['sites']
        self.assertIsNone(next(x for x in a if x['name']=='北投國小')['annual_mm']['2025'])
