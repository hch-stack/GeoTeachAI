"""Point membership in simplified public teaching boundaries. Python standard library only."""
import base64,hashlib,json,math,zlib
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DIGEST='6be8366337387569034b443218b69aa27f70285943a92ec74e550e728facbd47'
EPS=1e-9

@lru_cache(None)
def _data():
    b=(ROOT/'zones-data.json').read_bytes()
    if hashlib.sha256(b).hexdigest()!=DIGEST:
        raise ValueError('區界版本不一致，請重新載入')
    return json.loads(b)

def _record(name):
    if name not in _data():raise ValueError('請選擇已收錄的行政區或流域')
    return _data()[name]

@lru_cache(4)
def rings(name):
    data=json.loads(zlib.decompress(base64.b64decode(_record(name)[1])))
    paths=[]
    for a in data:
        x=y=0
        path=[]
        for i in range(0,len(a),2):
            x+=a[i];y+=a[i+1]
            path.append((x/1000000,y/1000000))
        paths.append(path)
    return paths

@lru_cache(4)
def _edge_bins(name):
    # Each edge only participates in latitude bands crossing its bounding box.
    result={}
    for path in rings(name):
        for (a,b),(c,d) in zip(path,path[1:]):
            for j in range(math.floor((min(b,d)-EPS)*100),math.floor((max(b,d)+EPS)*100)+1):
                result.setdefault(j,[]).append((a,b,c,d))
    return result

def classify(name,x,y):
    """Even-odd fill for separate islands and holes. Keep boundaries out of counts."""
    if not (-180<=x<=180 and -90<=y<=90):raise ValueError('無效經緯度')
    inside=False
    for a,b,c,d in _edge_bins(name).get(math.floor(y*100),()):
        if min(a,c)-EPS<=x<=max(a,c)+EPS and min(b,d)-EPS<=y<=max(b,d)+EPS:
            if abs((x-a)*(d-b)-(y-b)*(c-a))<=EPS*(abs(d-b)+abs(c-a)):
                return 'boundary'
        if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):inside=not inside
    return 'inside' if inside else 'outside'

def source(name):
    k=_record(name)[0]
    if k=='basin':
        return dict(title=name,period='檔案時間 2020，非調查年',
            credit='水利署 河川流域範圍圖，政府資料開放授權條款第 1 版，WGS84 五位小數。流域面非河道。',
            source=['https://data.gov.tw/dataset/9823'])
    if k=='adm0':
        return dict(title=name,period='Natural Earth 靜態教學底圖',
            credit='Natural Earth 1:10m 公眾領域，簡化 0.005°。邊界依底圖，非法律認定。',
            source=['https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip'])
    return dict(title=name,period='2025-10-31',
        credit='內政部地政司村里界合併簡化，政府資料開放授權條款第 1 版。僅供教學。',
        source=['https://data.gov.tw/dataset/130549'])

def stats(rows):
    """Count by source, averaging only nonmissing scalar observations, no area weights."""
    groups={}
    for r in rows:groups.setdefault(r['layer'],[]).append(r)
    out={}
    for k,group in groups.items():
        values={}
        for key in ('grid_m','station_m','slope_deg','river_km','instant_c','wind_ms','temp_c','rain_mm_day','氣溫_攝氏','降水量_毫米','雨日_天','風速_公尺每秒'):
            v=[r[key] for r in group if type(r.get(key)) in (float,int) and math.isfinite(r[key])]
            if v:values[key]=dict(n=len(v),mean=round(math.fsum(v)/len(v),6))
        out[k]=dict(count=len(group),fields=values)
    return out
