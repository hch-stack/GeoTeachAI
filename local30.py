"""python local30.py STAGING. autos=C-B0074-002, obs=O-A0001-001.
Build dependencies pyproj and opencc-python-reimplemented. Input sources in spatial/local.json."""
import csv,json,sys,hashlib
from pathlib import Path
from pyproj import Transformer
from opencc import OpenCC
d=Path(sys.argv[1]);root=Path('spatial')
def read(p):return json.loads(p.read_bytes())
def write(name,obj):
    b=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    (root/name).write_bytes(b)
    return hashlib.sha256(b).hexdigest()
places={}
def place(name,xy):
    xs,ys=zip(*xy)
    # smallest circular longitude interval for archipelagos
    xs=sorted(set(xs))
    i=max(range(len(xs)),key=lambda i:(xs[(i+1)%len(xs)]-xs[i])%360)
    w,e=xs[(i+1)%len(xs)],xs[i]
    places[name]=[round(t,5) for t in (w,min(ys),e,max(ys))]
cc=OpenCC('s2tw')
for p in sorted(Path('geo/adm0').glob('*.geojson')):
    for f in read(p)['features']:
        r=f['properties'];g=f['geometry']
        rings=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        name=cc.convert(r['zh'] or r['name'])+' '+r['name']+' '+r['id']
        place(name,[pt for poly in rings for pt in poly[0]])
t=Transformer.from_crs(3826,4326,always_xy=True)
for k in ['county','town']:
    for id,name,_,rings in read(Path('geo/'+k+'.json')):
        place(name,[t.transform(x,-y) for ring in rings for x,y in ring])
places['臺灣']=[118,21,123,26.5]
places['全球']=[-180,-90,180,90]
write('places.json',places)
meta={}
def save(k,title,period,source,credit,rows):
    fn=k+'.json'
    meta[k]=dict(title=title,period=period,source=source,credit=credit,file=fn,sha256=write(fn,rows))
auto=read(d/'autos')['cwaopendata']
obs=read(d/'obs')['cwaopendata']
ids={r['StationID'] for r in auto['resources']['resource']['data']['stationsStatus']['station'] if r['status']=='現存測站' and r['StationID'].startswith('C0')}
rows=[]
for r in obs['dataset']['Station']:
    if r['StationId'] not in ids:continue
    g=r['GeoInfo'];c,=[v for v in g['Coordinates'] if v['CoordinateName']=='WGS84']
    z=r['WeatherElement']
    def value(key,lo,hi):
        v=float(z[key])
        return v if lo<=v<=hi else None
    rows.append(dict(id=r['StationId'],name=g['CountyName']+r['StationName'],x=float(c['StationLongitude']),y=float(c['StationLatitude']),period=r['ObsTime']['DateTime'],instant_c=value('AirTemperature',-45,55),wind_ms=value('WindSpeed',0,120),station_m=float(g['StationAltitude'])))
assert len({r['period'] for r in rows})==1 and len({r['id'] for r in rows})==len(rows)
save('auto','臺灣自動站',rows[0]['period'],['https://data.gov.tw/dataset/9176','https://data.gov.tw/dataset/106682'],'中央氣象署 O-A0001-001 與 C-B0074-002 站碼交集，政府資料開放授權條款第1版。單次觀測，缺測留空。',rows)
print(len(places),len(rows),sum(r['instant_c'] is not None for r in rows))
write('local.json',meta)
borders=[]
for _,name,_,rings in read(Path('geo/county.json')):
    for ring in rings:
        borders.append([[round(a,5),round(b,5)] for a,b in (t.transform(x,-y) for x,y in ring)])
write('locator.json',borders)
