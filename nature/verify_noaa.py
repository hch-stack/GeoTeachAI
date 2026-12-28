"""Check the complete sampled surface against NOAA's 60 arc-second service.
Usage: python verify_noaa.py [local/spatial/relief.json] [--cache /tmp/path]
"""
import argparse, array, base64, concurrent.futures, hashlib, json, sys, time, zlib
from pathlib import Path
from urllib.request import urlopen

URL='https://www.ngdc.noaa.gov/thredds/dodsC/global/ETOPO2022/60s/60s_surface_elev_netcdf/ETOPO_2022_v1_60s_N90W180_surface.nc.ascii'
DIGEST='daafd00c80ecc012e092d4383c04f35516b4aabd28026590800a2ae35ce234f0'
MIRROR='https://raw.githubusercontent.com/hch-stack/GeoTeachAI/e67efceb2af0a6ad8b41741cfc771460aaa0d639/spatial/relief.json'
def load_grid(path=None):
    raw=Path(path).read_bytes() if path else urlopen(MIRROR,timeout=60).read()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('Unexpected grid version')
    obj=json.loads(raw)
    cells=array.array('h',zlib.decompress(base64.b64decode(obj['data'])))
    if sys.byteorder!='little':cells.byteswap()
    assert len(cells)==1440*720 and obj['nodata'] not in cells
    return cells

def fetch(piece,cache):
    start=900*piece+7
    uri=URL+f'?z[{start}:15:{start+885}][7:15:21592]'
    local=cache/f'etopo{piece}' if cache else None
    if local and local.exists(): raw=local.read_bytes()
    else:
        for n in range(3):
            try:
                with urlopen(uri,timeout=60) as response:
                    raw=response.read()
                break
            except Exception:
                if n==2: raise
                time.sleep(2**n)
    txt=raw.decode().splitlines()
    offset=txt.index('z.z[60][1440]')+1
    cells=[]
    for j,line in enumerate(txt[offset:offset+60]):
        key,*values=line.split(',')
        assert key==f'[{j}]' and len(values)==1440
        cells.extend(round(float(v)) for v in values)
    for axis,length,origin in [('lat',60,-89.875+15*piece),('lon',1440,-179.875)]:
        coords=txt[txt.index(f'z.{axis}[{length}]')+1]
        assert list(map(float,coords.split(',')))==[origin+i/4 for i in range(length)]
    if local: local.write_bytes(raw)
    return cells

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('grid',nargs='?')
    parser.add_argument('--cache',type=Path)
    args=parser.parse_args()
    if args.cache:args.cache.mkdir(exist_ok=True,parents=True)
    values=load_grid(args.grid)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for i,source in enumerate(pool.map(lambda x:fetch(x,args.cache),range(12))):
            ref=values[i*86400:(i+1)*86400]
            bad=[(k,a,b) for k,(a,b) in enumerate(zip(source,ref)) if a!=b]
            print(i,len(source),len(bad),bad[:3],flush=True)
            if bad:raise ValueError('Different elevations')
