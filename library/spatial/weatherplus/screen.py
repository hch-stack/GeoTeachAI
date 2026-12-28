"""Run with local NOAA .dly files for the listed candidates. Raw data stays outside the repository."""
from make import derive
from pathlib import Path
import hashlib,json,sys
def check(folder):
    rows=json.loads(Path('screen.json').read_bytes())
    for r in rows:
        p=folder/(r['station']+'.dly')
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        assert derive(p,counts_only=True)==r['valid_years']
        assert min(r['valid_years'])<27 and derive(p) is None
    print('Excluded',len(rows))
if __name__=='__main__':check(Path(sys.argv[1]))
