from pathlib import Path
import csv,io,json,hashlib,subprocess,sys,tempfile,unittest,zipfile
from unittest.mock import patch
from official import convert,choose

class Discovery(unittest.TestCase):
    def test_home(self):
        prefix=Path('index.html').read_bytes()[:1024]
        for p in ['start.html','finder.json']:
            self.assertIn((choose.BASE+'official/'+p).encode(),prefix)
        start=Path('official/start.html').read_text()
        self.assertLess(len(start.encode()),14000)
        for k in ['flow.zip','offline.zip','finder.json']:
            self.assertIn(choose.BASE+'official/'+k,start)
        for group in Path('official/groups').glob('*.html'):
            self.assertIn(choose.BASE+group.as_posix(),start)
    def test_offline(self):
        with zipfile.ZipFile('official/flow.zip') as a,zipfile.ZipFile('official/offline.zip') as z:
            for path in z.namelist():
                if path.endswith('.py'):
                    data=a.read(path)
                    if path=='__main__.py':data=data.replace(b'main()',b'main(offline=True)')
                else:data=Path(path).read_bytes()
                self.assertEqual(z.read(path),data,path)
            for r in json.loads(z.read('official/finder.json'))['series']:
                for item in json.loads(z.read(r['url'].removeprefix(choose.BASE))).values():
                    raw=z.read(item['csv'].removeprefix(choose.BASE))
                    self.assertEqual(hashlib.sha256(raw).hexdigest(),item['csv_sha256'])
        with tempfile.TemporaryDirectory() as folder:
            cmd=[sys.executable,'-I',str(Path('official/offline.zip').resolve())]
            result=subprocess.check_output(cmd+['2025年台灣各鄉鎮年底高齡人口比例','--compare','2018年臺灣鄉鎮年底高齡人口比例'],cwd=folder)
            out=json.loads(result.splitlines()[-1])
            self.assertFalse(out['verified'])
            p=Path(out['folder'])
            report=json.loads((p/'report.json').read_text())
            self.assertFalse(report['verified'])
            self.assertEqual(report['count'],368)
            self.assertEqual(report['analysis']['unit'],'百分點')
            self.assertIn('未即時查證',report['note'])
            result=subprocess.run(cmd+['2017年全球總人口'],cwd=folder,capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertEqual(len(list(Path(folder).iterdir())),1)
    def test_timeout(self):
        with patch.object(convert,'_fetch',side_effect=[TimeoutError(),b'ok']) as f:
            self.assertEqual(convert.download('world'),b'ok')
            self.assertEqual(f.call_count,2)
        with patch.object(convert,'_fetch',side_effect=ValueError('版本不符')) as f:
            with self.assertRaises(ValueError):convert.download('world')
            self.assertEqual(f.call_count,1)
