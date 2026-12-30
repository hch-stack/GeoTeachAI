import csv,hashlib,io,json,unittest,zipfile
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree
from official import choose,flow

def read(p):
    return json.loads(Path(p).read_text())

class Flow(unittest.TestCase):
    def test_pack(self):
        with zipfile.ZipFile('official/flow.zip') as z:
            for name in ('choose','flow','convert','local_tw'):
                self.assertEqual(z.read(name+'.py'),Path('official/'+name+'.py').read_bytes())
            pins={}
            exec(z.read('pins.py'),pins)
            for key,h in pins['ASSETS'].items():
                self.assertEqual(hashlib.sha256(Path(key).read_bytes()).hexdigest(),h)
            for p in Path('official/groups').glob('*.json'):
                for ref in read(p).values():
                    self.assertEqual(pins['RECORDS'][ref['key']],flow.record_hash(ref))
                    self.assertEqual(ref['recommendation'],flow.plan([ref]))
    def test_comparisons(self):
        with zipfile.ZipFile('official/flow.zip') as z:
            module={}
            exec(z.read('rendering.py'),module)
        for label,b,unit,mode in [
           ('2023年全球總人口','2018年全球總人口','人','intensity'),
           ('2023年全球65歲以上人口占比','2018年全球65歲以上人口占比','百分點','intensity'),
           ('2025年臺灣鄉鎮市區香蕉全年收量','','公斤','amount'),
           ('2023年全球總人口','2023年全球65歲以上人口占比','人','amount')]:
            result=choose.choose(label,b,read=read)
            files={r['key']+'.csv':Path('official/'+r['key']+'.csv').read_bytes() for r in result['evidence']}
            out=flow.produce(result,files,SimpleNamespace(**module),read)
            report=json.loads(out['report.json'])
            self.assertEqual(report['analysis']['unit'],unit)
            self.assertEqual(report['analysis']['mode'],mode)
            self.assertNotIn('未即時查證',report['note'])
            for name in ('map.svg','print.svg'):
                self.assertTrue(ElementTree.fromstring(out[name]).findall('.//*[@data-part="legend"]'))
            data=list(csv.reader(io.StringIO(out['values.csv'].decode('utf-8-sig'))))[1:]
            self.assertEqual(len(data),report['count'])
            for row in data:
                expected=float(row[1])-float(row[2]) if mode=='intensity' else float(row[1])
                self.assertAlmostEqual(float(row[-1]),expected)
        self.assertEqual(choose.choose('2018年全球總人口','2023年全球總人口',read=read)['action'],'stop')
