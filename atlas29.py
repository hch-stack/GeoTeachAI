"""Build with python atlas29.py <staging directory>. Input URLs in atlas.json and paired.json.
geo0..11 each store [URL, rows] decoded via spatial.elevation.decode (15-cell stride starting at 7).
dem.bin is GLO90 mosaic warped to EPSG:4326 with GDAL -te 119 21 123 26 -ts 1600 2000
-r average -ot Int16 -dstnodata -32768 -of ENVI. rivers.geojson via ogr2ogr -simplify 30
-t_srs EPSG:4326 -lco COORDINATE_PRECISION=5 from riverlin.shp. manstations is CWA station JSON.
Use .url sidecars for each downloaded tif, tide station and XRS file.
"""
import sys,base64,zlib,csv,json,hashlib,datetime
from pathlib import Path
import numpy as np,h5py
d=Path(sys.argv[1])
def read(name):return json.loads((d/name).read_bytes())
def url(name):return (d/(name+'.url')).read_text().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
catalog={}
def save(key,data,title,credit,urls):
    p=Path('spatial',key+'.json')
    write(p,data)
    catalog[key]=dict(file=p.name,title=title,credit=credit,source=urls,sha256=sha(p))
def grid(key,a,x,y,s,*meta):
    assert np.isfinite(a).all() and a.min()>=-32768 and a.max()<32000
    save(key,dict(x0=x,y0=y,step=s,width=a.shape[1],height=a.shape[0],nodata=-32768,
       encoding='south to north rows, west to east, cell centers, m, int16 LE zlib base64',
       data=base64.b64encode(zlib.compress(np.rint(a).astype('<i2').tobytes(),9)).decode()),*meta)
urls,rows=zip(*(read('geo'+str(i)) for i in range(12)))
a=np.vstack(rows)
assert a.shape==(720,1440) and -12000<a.min()<-7000 and 6000<a.max()<9000
grid('relief',a,-179.875,-89.875,.25,'全球地形與海深 · 15 分','NOAA NCEI ETOPO 2022 surface 60″ 每 15 格取一點，EGM2008，含海底。',urls)
grid('surface',np.fromfile(d/'dem.bin','<i2').reshape(2000,1600)[::-1],119.00125,21.00125,.0025,
     '臺灣地表 · 9 秒','GLO-90 地表平均，EGM2008。produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.',
     ['https://registry.opendata.aws/copernicus-dem/']+[url(p.name) for p in sorted(d.glob('Cop*.tif')) if '_N26_' not in p.name])
lines=[]
for f in read('rivers.geojson')['features']:
    g=f['geometry']
    for line in (g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]):
        lines.append([f['properties']['NAME'],line])
save('streams',lines,'臺灣河川與支流','經濟部水利署 RIVERLIN，政府資料開放授權條款第1版，原圖簡化 30 公尺，分段保存，非即時水情。',['https://data.gov.tw/dataset/25780',url('line.zip')])
stations=read('manstations')['cwaopendata']['resources']['resource']['data']['stationsStatus']['station']
out={}
for name,key,period,*vals in list(csv.reader(open('inquiry/normal.csv',encoding='utf-8-sig')))[1:]:
    r,=[r for r in stations if r['StationName']==name and r['StationStartDate']<='2020-12-31'<=(r['StationEndDate'] or '9999')]
    s=out.setdefault(name,dict(id=r['StationID'],station_m=float(r['StationAltitude']),name=name,x=float(r['StationLongitude']),y=float(r['StationLatitude']),period=period,notes=r['Notes']))
    assert len(vals)==13 and s['period']==period
    s[key]=list(map(float,vals))
assert len(out)==25
save('stations',list(out.values()),'臺灣測站常年值','中央氣象署，政府資料開放授權條款第1版，1 至 12 月及年值。2020 年底站址參考，期間可能遷站。',['https://www.cwa.gov.tw/V8/C/C/Statistics/monthlymean.html','https://data.gov.tw/dataset/106682','https://www.cwa.gov.tw/V8/C/information.html'])
write('spatial/atlas.json',catalog)
print(len(lines),list(out['高雄']))
def tide(k):
    rows=read(k)['data']
    return {r['t']:float(r['v']) for r in rows if r['q']=='v' and r['f']=='0,0,0,0'}
def solar(k):
    start=datetime.datetime(2000,1,1,12)
    with h5py.File(d/k) as f:
        assert f['time'].attrs['units']==b'seconds since 2000-01-01 12:00:00 UTC'
        return {(start+datetime.timedelta(seconds=int(t))).strftime('%Y-%m-%d %H:%M'):float(v)
                for t,v,q in zip(f['time'][:],f['xrsb_flux'][:],f['xrsb_flag'][:]) if q==0 and v>0}
result=[]
for method,keys,labels,unit,expected,rule in [
(tide,['tide9414750','tide9415020'],['Alameda','Point Reyes'],'m',240,'NOAA CO-OPS 每 6 分鐘，各站當地平均海面，q=v 且 f 全零。比較各站當日極差，地點與基準不同。'),
(solar,['x16','x18'],['GOES-16','GOES-18'],'W/m²',1436,'NOAA NCEI XRS-B 每分鐘平均，旗標 0 且正值，比較軟 X 射線通量，不能直接推論地面天氣。')]:
    a,b=map(method,keys)
    pairs=[[t,a[t],b[t]] for t in sorted(a.keys()&b.keys())]
    assert len(pairs)==expected and all(t.startswith('2024-05-10') for t,*_ in pairs)
    stats=[]
    for i in [1,2]:
        v=max(pairs,key=lambda r:r[i])
        stats.append(dict(peak=v[i],utc=v[0],span=round(v[i]-min(r[i] for r in pairs),14)))
    result.append(dict(columns=['UTC']+labels,unit=unit,rule=rule,scope='不同觀測設備，共用機構及處理流程，無法排除共同偏差。',source=[url(k) for k in keys],sha256=[sha(d/k) for k in keys],n=len(pairs),stats=stats,rows=pairs))
    print(stats)
write('review/paired.json',result)
