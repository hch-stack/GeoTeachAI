"""Offline: python workshop/practice_prepare.py path/to/1991_2020/koppen_geiger_1p0.tif"""
import json,sys
from pathlib import Path
import numpy as np,contourpy,rasterio
root=Path('workshop')
def read(p):return json.loads(Path(p).read_text())
def save(k,d):(root/(k+'.json')).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
extra={}
lessons=read('curriculum.json')['items']
def bank(key,title):
    extra[key]=dict(title=title,group=key,items={})
    return extra[key]['items']
weather=bank('monthly','氣候圖判讀')
known={a['source'] for a in read(root/'banks.json')['climate']['items'].values()}
months={}
for i,f in enumerate(read('spatial/climate.geojson')['features']):
    p=f['properties']
    if p['name'] in known:continue
    known.add(p['name'])
    site={74:'塞內加爾達卡',112:'孟加拉達卡'}.get(i,p['name'])
    code='m%03d'%i
    weather[code]=dict(name=site,ll=f['geometry']['coordinates'],source=p['card'])
    assert len(p['temp_c'])==len(p['rain_mm_day'])==12 and min(p['rain_mm_day'])>=0 and min(p['temp_c'])>-100
    months[code]=[p['temp_c'],p['rain_mm_day']]
save('monthly',months)
grid=read('spatial/tw.json')
dem=np.array(grid['rows'])
profiles=bank('profile','等高線與地形剖面')
sections={}
for i,lat in enumerate([22.45,22.65,22.85,23.05,23.25,23.45,23.65,23.85,24.05,24.25,24.45,24.65]):
    idx=lambda v,ax:round((v-grid[ax+'0'])/grid['step'])
    j=idx(lat,'y')
    l,r=idx(120.05,'x'),idx(121.95,'x')
    z=dem[j-15:j+16,l:r+1]
    code='p'+str(i)
    x=grid['x0']+l*grid['step'];y=grid['y0']+j*grid['step']
    cg=contourpy.contour_generator(z=z)
    paths={}
    for height in range(0,4000,500):
        paths[height]=''.join('M'+' '.join('%.2f,%.2f'%(a,30-b) for a,b in line) for line in cg.lines(height))
    profiles[code]=dict(name=f'臺灣 {y:.2f}°N 東西剖面',ll=[round(x,4),round(y,4)],source='ETOPO 2022')
    sections[code]=dict(z=z[15].round().astype(int).tolist(),paths=paths,end=round(grid['x0']+r*grid['step'],4))
save('sections',sections)
with rasterio.open(sys.argv[1]) as ds:
    assert ds.shape==(180,360) and ds.bounds.left==-180 and ds.bounds.top==90
    kg=ds.read(1)
assert kg.min()==0 and kg.max()==30
def runs(arr):
    paths={}
    for y,row in enumerate(arr):
        for k in set(row)-{0}:
            for l,r in np.flatnonzero(np.diff(np.r_[False,row==k,False])).reshape(-1,2):
                paths.setdefault(int(k),[]).append(f'M{l} {y}h{r-l}v1H{l}Z')
    return {k:''.join(v) for k,v in paths.items()}
regions=bank('zones','全球氣候帶判讀')
veg=bank('potential','典型植被推論')
# Only six selected climate analogues. Unmatched cells have no vegetation inference.
groups=np.array([0]+[1]*3+[2]*4+[3]*9+[4]*12+[5]*2)
analogs=np.zeros(31,dtype=int)
for i,ids in enumerate([[1],[3],[4,5],[6,7],[8,9,10],[29]],1):analogs[ids]=i
save('zones',runs(groups[kg]))
save('potential',runs(analogs[kg]))
labels=['','熱帶','乾燥帶','溫帶','冷帶','極地']
types=['','熱帶雨林','熱帶莽原','沙漠疏生植被','半乾燥草原','硬葉林與灌叢','苔原']
for k,bank_,arr,names in [('zones',regions,groups[kg],labels),('potential',veg,analogs[kg],types)]:
    for i in range(1,len(names)):
        ys,xs=np.where(arr==i)
        # Interior cells only. Use different longitude sectors where possible.
        spots=[(int(x),int(y)) for x,y in zip(xs,ys) if 4<x<356 and 4<y<176 and np.all(arr[y-2:y+3,x-2:x+3]==i)]
        if not spots:spots=[(int(x),int(y)) for x,y in zip(xs,ys) if np.all(arr[y-1:y+2,x-1:x+2]==i)]
        assert spots
        first=spots[len(spots)//2]
        second=max(spots,key=lambda p:min(abs(p[0]-first[0]),360-abs(p[0]-first[0]))+abs(p[1]-first[1]))
        for suffix,(x,y) in zip('ab',[first,second]):
            lon,lat=x-179.5,89.5-y
            bank_[k[0]+str(i)+suffix]=dict(name=names[i],ll=[lon,lat],source=int(kg[y,x]),zone=i)
save('practice',extra)
print({k:len(v['items']) for k,v in extra.items()})
