"""Recompute the 17 published station series directly from NOAA GHCN-Daily."""
import concurrent.futures
import json, sys, tempfile, subprocess
from pathlib import Path
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]/'library/spatial/weather'
def check():
    if not __debug__:raise RuntimeError('請不要關閉檢查。')
    with tempfile.TemporaryDirectory() as folder:
        def fetch(row):
            code=row['id'][3:]
            url='https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/'+code+'.dly'
            if row['source']!=url or not code.isalnum():raise ValueError(code)
            with urlopen(url,timeout=45) as r:
                data=r.read(16000001)
                if len(data)>16000000 or r.status!=200:raise ValueError(code)
                (Path(folder)/(code+'.dly')).write_bytes(data)
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(fetch,json.loads((ROOT/'index.json').read_text())))
        subprocess.run([sys.executable,'-E','audit.py',folder,'--live'],cwd=ROOT,check=True)
if __name__=='__main__':check()
