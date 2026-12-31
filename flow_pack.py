from pathlib import Path
import hashlib,json,zipfile
from official.flow import record_hash

def publish():
    base=Path('official')
    paths=['geo/world.json','geo/county.json','geo/town.json','overlay-world.json','overlay-tw.json']
    assets={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
    records={r['key']:record_hash(r) for path in sorted((base/'groups').glob('*.json')) for r in json.loads(path.read_text()).values()}
    files={k+'.py':(base/(k+'.py')).read_bytes() for k in ('choose','convert','local_tw','flow','intent')}
    files['pins.py']=('ASSETS='+repr(assets)+'\nRECORDS='+repr(records)).encode()
    files['rendering.py']=b'\n'.join(Path(k+'.py').read_bytes() for k in ('chart','stat_plot','print_svg'))
    files['__main__.py']=b"""from flow import main
try:
    raise SystemExit(main())
except Exception as e:
    raise SystemExit('Verification or rendering stopped: '+str(e))
"""
    with zipfile.ZipFile(base/'flow.zip','w') as z:
        for k,data in files.items():
            z.writestr(zipfile.ZipInfo(k),data)

def offline():
    """Release step. CI compares decompressed entries for zlib portability."""
    root=Path('official')
    with zipfile.ZipFile(root/'flow.zip') as live, zipfile.ZipFile(root/'offline.zip','w') as out:
        def add(name,data):
            out.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        for name in live.namelist():
            data=live.read(name)
            if name=='__main__.py':data=data.replace(b'main()',b'main(offline=True)')
            add(name,data)
        for path in [root/'finder.json',*sorted((root/'groups').glob('*.json')),
                     *[root/(k+'.csv') for k in json.loads((root/'sources.json').read_text())],
                     *[Path('geo/'+k+'.json') for k in ('world','county','town')],
                     Path('overlay-world.json'),Path('overlay-tw.json')]:
            add(path.as_posix(),path.read_bytes())

if __name__=='__main__':
    publish()
    offline()
