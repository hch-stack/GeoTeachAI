from pathlib import Path
import hashlib,json,zipfile
from official.flow import record_hash

def publish():
    base=Path('official')
    paths=['geo/world.json','geo/county.json','geo/town.json','overlay-world.json','overlay-tw.json']
    assets={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
    records={r['key']:record_hash(r) for path in sorted((base/'groups').glob('*.json')) for r in json.loads(path.read_text()).values()}
    files={k+'.py':(base/(k+'.py')).read_bytes() for k in ('choose','convert','local_tw','flow')}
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
