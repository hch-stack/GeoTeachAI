"""Run python spatial/zones_build.py from the repository root. Requires pyproj and shapely 2."""
import shapely as geo
import json,base64,zlib,hashlib
from pathlib import Path
from pyproj import Transformer
root=Path('spatial')
def read(p):return json.loads(Path(p).read_bytes())
def pack(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
places=read(root/'places.json')
boxes={}
shapes={}
def register(name,rings,kind):
    if name in boxes:raise ValueError(name)
    encoded=[]
    for ring in rings:
        x=y=0
        path=[]
        for u,v in ring:
            i,j=round(u*1000000),round(v*1000000)
            path.extend([i-x,j-y])
            x,y=i,j
        assert path[:2]==[x,y] and len(path)>=8
        encoded.append(path)
    if name.endswith(' Antarctica ATA'):
        box=[-180,-90,180,-60.5162]
    elif name in places and name!='臺灣':
        w,s,e,n=places[name]
        # Outward rounding protects the editable rectangular envelope.
        w=max(-180,round(w-.00001,6));e=min(180,round(e+.00001,6))
        s=max(-90,round(s-.00001,6));n=min(90,round(n+.00001,6))
        box=[w,s,e,n]
    else:
        xs,ys=zip(*(pt for r in rings for pt in r))
        box=[round(min(xs)-.000001,6),round(min(ys)-.000001,6),round(max(xs)+.000001,6),round(max(ys)+.000001,6)]
    boxes[name]=box
    shapes[name]=[kind,base64.b64encode(zlib.compress(pack(encoded),9)).decode()]
t=Transformer.from_crs(3826,4326,always_xy=True)
counties=[]
for group in ['county','town']:
    for code,name,_,raw in read('geo/'+group+'.json'):
        rings=[[t.transform(x,-y) for x,y in ring] for ring in raw]
        register(name,rings,group)
        if group=='county':counties.append(geo.build_area(geo.MultiLineString(rings)))
country=geo.union_all(counties)
assert country.is_valid
register('臺灣',[list(r.coords) for p in geo.get_parts(country) for r in [p.exterior,*p.interiors]],'county')
for f in read(root/'basins.geojson')['features']:
    if f['properties']['review']:continue
    assert f['geometry']['type']=='Polygon'
    register(f['properties']['name']+'流域',f['geometry']['coordinates'],'basin')
for file in sorted(Path('geo/adm0').glob('*.geojson')):
    key,=[k for k in places if k.endswith(' '+file.stem)]
    f,=read(file)['features']
    g=f['geometry']
    polygons=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    register(key,[r for poly in polygons for r in poly],'adm0')
for name,d in [('zones.json',boxes),('zones-data.json',shapes)]:
    b=pack(d)
    (root/name).write_bytes(b)
    print(name,len(d),len(b),hashlib.sha256(b).hexdigest())
