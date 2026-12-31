"""Offline verification against the local WGS84 files. Optional Shapely 2 and PyProj."""
import asyncio
import json
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from pyproj import Geod
from shapely.geometry import shape
from .compose import BASE, build, circle, plan, validate

async def read(url):
    assert url.startswith(BASE)
    return Path(url[len(BASE):]).read_bytes()

async def verify():
    for x,y,r in [(120.95727,23.47,5),(-73,42,1),(30,-65,500)]:
        mask=circle(x,y,r)
        geod=Geod(ellps='WGS84')
        assert all(abs(geod.inv(x,y,a,b)[2]-r*1000)<.001 for a,b in mask.exterior.coords)
        z,w,n,e,s=plan(mask.bounds)
        assert (s-n+1)*(e-w+1)<=20 and z<=12
    for bounds in [(170,1,-170,2),(0,80,1,86),(0,3,1,3)]:
        try:validate(bounds)
        except ValueError:continue
        raise AssertionError(bounds)
    for area,layers in [('county-66000',['河川','臺鐵車站','鄉鎮界']),('JPN',['河川','城市']),
                        ('tw-county',['氣象站','縣市界']),('town-09007010',['鄉鎮界'])]:
        result=await build(dict(name=area,area=area,layers=layers),read)
        ET.fromstring(result['svg'])
        fc=json.loads(result['geo'])
        region=shape(fc['features'][0]['geometry']).buffer(1e-8)
        from shapely import prepare
        prepare(region)
        rows=fc['features'][1:]
        assert rows and all(region.covers(shape(f['geometry'])) for f in rows)
        if area=='county-66000':
            assert {f['properties']['source_file'] for f in rows if f['properties']['layer']=='河川'}=={'gis/tw-streams.geojson','gis/tw-rivers.geojson'}
            assert len({f['properties']['code'] for f in rows if f['properties']['layer']=='鄉鎮界'})==29
        print(area,Counter(f['properties']['layer'] for f in rows))
    try:await build(dict(name='日本',area='JPN',layers=['臺鐵車站']),read)
    except ValueError as error:assert '沒有可畫' in str(error)
    else:raise AssertionError('Empty layer did not stop export')

if __name__=='__main__':asyncio.run(verify())
