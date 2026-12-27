"""Python 3.9+ spatial joins on the local GeoTeachAI package. No network."""
import argparse, csv, json, math, hashlib
from pathlib import Path
from functools import lru_cache
from math import sin, cos, radians, acos, asin, sqrt

ROOT=Path(__file__).resolve().parent
INDEX=json.loads((ROOT/'layers.json').read_text(encoding='utf-8'))
R=6371.0088

@lru_cache(None)
def load(key):
    spec=INDEX[key]
    data=(ROOT/spec['file']).read_bytes()
    if hashlib.sha256(data).hexdigest()!=spec['sha256']:
        raise ValueError('檔案與目錄版本不合 '+key)
    return json.loads(data)

def register_grid(path):
    if __package__:from .elevation import load_grid
    else:from elevation import load_grid
    grid=load_grid(path)
    INDEX['region']={k:v for k,v in grid.items() if k!='rows'}
    INDEX['region']['title']='按需地形'
    return grid

def period_candidates(young,old):
    if young is None or old is None:return []
    if not 0<=young<=old:raise ValueError('地質年代界線順序錯誤')
    return [r['period'] for r in INDEX['geology']['periods'] if r['young_ma']<old and r['old_ma']>young]

def sample(grid,x,y):
    if grid.get('wraps') and x<grid['x0']-grid['step']/2:x+=360
    if grid.get('point') and (abs(x-grid['bbox'][0])>1e-9 or abs(y-grid['bbox'][1])>1e-9):return None
    r=grid['rows']
    i=math.floor((x-grid['x0'])/grid['step']+.5+1e-9)
    j=math.floor((y-grid['y0'])/grid['step']+.5+1e-9)
    if not 0<=j<len(r) or not 0<=i<len(r[j]):return None
    return r[j][i]

def ring_status(ring,x,y):
    inside=False
    for (a,b),(c,d) in zip(ring,ring[1:]):
        if min(a,c)<=x<=max(a,c) and min(b,d)<=y<=max(b,d) and abs((x-a)*(d-b)-(y-b)*(c-a))<1e-13:
            return 'boundary'
        if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):inside=not inside
    return 'inside' if inside else 'outside'

def polygon_status(rings,x,y):
    state=ring_status(rings[0],x,y)
    if state!='inside':return state
    for hole in rings[1:]:
        hit=ring_status(hole,x,y)
        if hit=='boundary':return hit
        if hit=='inside':return 'outside'
    return state

@lru_cache(None)
def boxes(key):
    result=[]
    for f in load(key)['features']:
        coords=f['geometry']['coordinates']
        xs,ys=zip(*coords[0])
        result.append((min(xs),max(xs),min(ys),max(ys),coords,f['properties']))
    return result

def within(key,x,y):
    hits=[]
    for w,e,s,n,poly,p in boxes(key):
        if w<=x<=e and s<=y<=n:
            hit=polygon_status(poly,x,y)
            if hit!='outside':hits.append(dict(status=hit,**p))
    return hits

def unit(x,y):
    a,b=radians(x),radians(y)
    return (cos(a)*cos(b),sin(a)*cos(b),sin(b))

def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]

def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def segment(a,b):
    n=cross(a,b)
    norm=sqrt(dot(n,n))
    if norm<1e-12:return None
    n=tuple(x/norm for x in n)
    return a,b,n,cross(n,a),cross(b,n)

@lru_cache(None)
def segments(key):
    result=[]
    for f in load(key)['features']:
        g=f['geometry']
        for line in (g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]):
            pts=[unit(*p) for p in line]
            for a,b in zip(pts,pts[1:]):
                seg=segment(a,b)
                if seg:result.append(seg)
    return result

def nearest(key,x,y):
    p=unit(x,y)
    endpoint=-1.
    arc=1.
    for a,b,n,u,v in segments(key):
        endpoint=max(endpoint,dot(a,p),dot(b,p))
        if dot(u,p)>=0 and dot(v,p)>=0:arc=min(arc,abs(dot(n,p)))
    return R*min(asin(arc),acos(min(1,endpoint)))

def join(x,y,layers,grid=None):
    if not (-180<=x<=180 and -90<=y<=90):raise ValueError('需要有效經度、緯度')
    result={}
    for k in layers:
        if k in ('lakes','basins','ice'):result[k]=within(k,x,y)
        elif k=='cover':
            result[k]=[]
            for tile in load('cover'):
                code=sample(tile,x,y)
                if code:result[k].append(dict(tile=tile['card'],code=code,label=INDEX['cover']['classes'][str(code)]))
        elif k in ('rivers','coasts','plates'):result[k+'_km']=nearest(k,x,y)
        elif k in ('tw','bd','aus','south'):result[k+'_m']=sample(load(k),x,y)
        else:raise ValueError('疊加層須為線、面或格網')
    if grid is not None:result["region_m"]=sample(grid,x,y)
    return result

def select(key,layers,bbox=(-180,-90,180,90),year=None,card=None,grid=None):
    w,s,e,n=bbox
    if not (-180<=w<=180 and -180<=e<=180 and -90<=s<=n<=90):raise ValueError('無效範圍')
    if year is not None and year not in {'quakes':range(2020,2025),'volcano':range(1900,2025)}.get(key,()):raise ValueError('年份超出資料範圍')
    if card and key not in ('climate','profiles','ocean','soil'):raise ValueError('此圖層不支援資料卡篩選')
    if key not in ('quakes','climate','profiles','ocean','soil','geology','volcano'):raise ValueError('請先選點圖層')
    for f in load(key)['features']:
        x,y=f['geometry']['coordinates']
        p=f['properties']
        if not (s<=y<=n and (w<=x<=e if w<=e else x>=w or x<=e)):continue
        if year and str(p.get('utc',p.get('year')))[:4]!=str(year):continue
        if key=='geology':p=dict(p,overlapping_periods=period_candidates(p['young_ma'],p['old_ma']))
        if card and p['card']!=card:continue
        yield dict(lon=x,lat=y,**p,**join(x,y,layers,grid))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('points')
    a.add_argument('layers',nargs='*')
    a.add_argument('--grid')
    a.add_argument('--bbox',nargs=4,type=float,default=(-180,-90,180,90))
    a.add_argument('--year',type=int)
    a.add_argument('--card')
    opt=a.parse_args()
    grid=register_grid(opt.grid) if opt.grid else None
    rows=list(select(opt.points,opt.layers,opt.bbox,opt.year,opt.card,grid))
    if grid:opt.layers.append('region')
    if not rows:raise SystemExit('此範圍沒有相符樣點，不能判為零。')
    print(json.dumps(dict(rows=rows,layers={k:INDEX[k] for k in [opt.points,*opt.layers]},
        method='WGS84 經緯度，球面最近線段公里，格網最近格心。null 為超出格網或缺值，空陣列為未命中所選圖形。邊界須核對。時間不同僅可定位，不能直接推論因果。'),ensure_ascii=False,allow_nan=False))
