"""Offline build from local GeoTeachAI snapshots. Requires Shapely 2 and pyproj."""
import json
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import linemerge

root=Path(__file__).parent

def load(path):
    return json.loads(path.read_text())

def prepare():
    town=load(root.parent/'library/data/taiwan/TWPD2024.json')
    assert len({r['code'] for r in town})==len(town)==368
    assert all(str(r['period'])=='2024' for r in town)
    base=load(root/'regions.json')['tw']
    w,s,e,n=base['bounds']
    scale=1000/(n-s)
    def xy(x,y):
        return round((x-w)*scale,2),round((n-y)*scale,2)
    def path(p):
        return ''.join('M'+' '.join('%g,%g'%xy(x,y) for x,y in r.coords)+'Z' for r in [p.exterior,*p.interiors])
    transform=Transformer.from_crs(4326,3826,always_xy=True)
    grid=load(root.parent/'spatial/tw.json')
    step=grid['step']
    data=[(grid['x0']+i*step,grid['y0']+j*step,z) for j,row in enumerate(grid['rows']) for i,z in enumerate(row)]
    lon,lat,z=zip(*data)
    x,y=transform.transform(lon,lat)
    counties={}
    for code,name,_,rings in load(root.parent/'geo/county.json'):
        if code not in base['points']:continue
        polygons=[Polygon([(a,-b) for a,b in r]).buffer(0) for r in rings if len(r)>=4]
        p=max(polygons,key=lambda r:r.area)
        for q in polygons:
            if q!=p and p.contains(q):p=p.difference(q)
        _,px,py=base['points'][code]
        assert p.contains(Point(w+px/scale,n-py/scale))
        heights=[v for v,inside in zip(z,contains_xy(p,x,y)) if inside]
        assert heights
        rows=[r for r in town if r['code'].startswith(code)]
        assert all(r['name'].startswith(name) for r in rows)
        area=sum(Decimal(str(r['area_km2'])) for r in rows)
        pop=sum(r['population'] for r in rows)
        counties[code]=dict(name=name,point=[px,py],d=path(p.simplify(110)),population=pop,area=float(area),
                            density=round(pop/area),cells=len(heights),high=sum(v>=1000 for v in heights))
    quake=next(f for f in load(root.parent/'spatial/quakes.geojson')['features'] if f['properties']['id']=='us7000m9g4')
    event=quake['properties']
    event['local']=datetime.fromisoformat(event['utc']).astimezone(timezone(timedelta(hours=8))).isoformat()
    event['point']=xy(*transform.transform(*quake['geometry']['coordinates']))
    event['lonlat']=quake['geometry']['coordinates']
    banks=load(root/'nature.json')['tw_rivers']['points']
    # Merge contiguous RIVERLIN segments to keep monochrome dashes legible.
    lines=load(root/'tw_rivers.json')['rivers'].split('M')[1:]
    merged=linemerge([LineString([tuple(map(float,p.split(','))) for p in line.split()]) for line in lines])
    river_path=''.join('M'+' '.join('%g,%g'%(x,y) for x,y in line.simplify(.45).coords) for line in merged.geoms)
    return dict(counties=counties,relief=load(root/'tw_ranges.json'),rivers=river_path,
                points={k:banks[k] for k in ['zhuoshui','beinan']},event=event,
                sources=['https://data.gov.tw/dataset/8410','https://data.gov.tw/dataset/130549',
                         'https://data.gov.tw/dataset/25780','https://www.ncei.noaa.gov/products/etopo-global-relief-model',
                         'https://earthquake.usgs.gov/earthquakes/eventpage/'+event['id']])
if __name__=='__main__':
    (root/'tw8.json').write_text(json.dumps(prepare(),ensure_ascii=False,separators=(',',':'))+'\n')
