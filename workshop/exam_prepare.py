"""Offline: python workshop/exam_prepare.py cache_dir (see exam.txt)."""
import json,sys,math
from pathlib import Path
from shapely.geometry import shape
from shapely.ops import polylabel
from pyproj import Transformer

root=Path('workshop')
cache=Path(sys.argv[1])
def read(path):return json.loads(Path(path).read_text())
def save(name,data):(root/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
def xy(lon,lat):return [round((180+lon)*1000/360,2),round((90-lat)*1000/360,2)]
def line(points):return 'M'+' '.join('%g,%g'%tuple(xy(*p)) for p in points)
banks={}
def add(k,title,group,code,name,ll,ref):
    b=banks.setdefault(k,dict(title=title,group=group,items={}))
    b['items'][code]=dict(name=name,ll=list(ll),source=ref)
for k,m in read(root/'nature-sources.json').items():
    for code,item in m.items():
        add(k,read(root/'nature.json')[k]['title'],dict(tw_ranges='tw',tw_rivers='tw').get(k,k),code,item['name'],item['lonlat'],item['sourceKey'])
for row in """plain west 嘉南平原 120.31 23.32 新營
plain east 蘭陽平原 121.77 24.68 羅東
plain south 屏東平原 120.54 22.55 潮州
basin taipei 臺北盆地 121.50 25.06667 GeoNames1668339
basin taichung 臺中盆地 120.64 24.12 南屯
basin puli 埔里盆地 120.97 23.97 埔里
hill miaoli 苗栗丘陵 120.79 24.47 銅鑼東側
hill hengchun 恆春丘陵 120.81 22.09 滿州西側
shore cape 三貂角 122.00222 25.00926 GeoNames1669966
shore cliff 清水斷崖 121.69317 24.2188 GeoNames6643040
shore yehliu 野柳岬 121.70111 25.21725 GeoNames1665581""".splitlines():
    k,code,name,x,y,ref=row.split()
    add(k,dict(plain='平原',basin='盆地',hill='丘陵',shore='海岸地標')[k],'tw',code,name,[float(x),float(y)],ref)
water=[]
for lake in (True,False):
    fs=read(cache/('lakes.json' if lake else 'rivers_lake_centerlines.json'))['features']
    for ref,name in ([('Lake Superior','蘇必略湖'),('Lake Victoria','維多利亞湖'),('Lake Baikal','貝加爾湖'),('Lago Titicaca','的的喀喀湖'),('Lake Tanganyika','坦干伊喀湖')] if lake else [('Amazonas','亞馬孫河'),('Chang Jiang','長江'),('Danube','多瑙河'),('Mississippi','密西西比河'),('Nile','尼羅河'),('Volga','伏爾加河'),('Suez Canal','蘇伊士運河'),('Panama Canal','巴拿馬運河')]):
        g=shape(next(f['geometry'] for f in fs if f['properties']['name']==ref and (lake or f['properties']['featurecla']=='River')))
        if lake:
            p=polylabel(g,.01)
            water.append(line(g.exterior.coords)+'Z')
        else:
            p=g.interpolate(.5,normalized=True)
            water.extend(line(a.coords) for a in g.geoms)
        k='lake' if lake else 'canal' if 'Canal' in ref else 'river'
        add(k,dict(lake='湖泊',canal='運河',river='世界河川')[k],'water',ref.lower().replace(' ','_'),name,p.coords[0],ref)
for k,name,x,y in [('gibraltar','直布羅陀海峽',-5.55,35.97),('malacca','麻六甲海峽',100,4.2),('taiwan','臺灣海峽',119.4,24),('bering','白令海峽',-168.9,65.7),('drake','德雷克海峽',-64,-58)]:
    add('strait','海峽','water',k,name,[x,y],'教學海域代表點')
save('water.json',{'water':''.join(water)})
climates={'新加坡':('熱帶雨林氣候','熱帶雨林'),'基桑加尼':('熱帶雨林氣候','熱帶雨林'),'利雅德':('熱帶沙漠氣候','沙漠疏生植被'),'亞斯文':('熱帶沙漠氣候','沙漠疏生植被'),'開普敦':('地中海型氣候','硬葉灌叢'),'雅典':('地中海型氣候','硬葉灌叢')}
for f in read('spatial/climate.geojson')['features']:
    p=f['properties']
    if p['name'] in climates:
        c,v=climates[p['name']]
        add('climate','氣候與自然植被','climate',p['card'],c+'／'+v,f['geometry']['coordinates'],p['name'])
        r=p['rain_mm_day']
        banks['climate']['items'][p['card']]['cue']=p['name']+' '+str(round(r[0],1))+'／'+str(round(r[6],1))
for k,name,x,y,u,v in [('ne','東北信風',-148,17,-1,-1),('se','東南信風',-110,-18,-1,1),('west','盛行西風',-30,48,1,1),('wests','盛行西風',76,-48,1,-1),('sw','西南季風',65,14,1,1),('winter','東北季風',115,15,-1,-1)]:
    add('wind','行星風系與季風','wind',k,name,[x,y],'理想風帶' if k not in ('sw','winter') else '七月' if k=='sw' else '一月')
    banks['wind']['items'][k]['flow']={'u':u,'v':v}
# Trace short streamlines only through four valid ocean samples. Never bridge missing cells.
uv={(x,y):(u,v) for x,y,u,v in read(cache/'ocean.json')['table']['rows'] if u is not None and v is not None}
def trace(x,y,sign):
    seq=[]
    for _ in range(28):
        a,b=math.floor(x-.125)+.125,math.floor(y-.125)+.125
        cells=[(i,j) for i in (a,a+1) for j in (b,b+1)]
        if any(c not in uv for c in cells):break
        u,v=[sum((1-abs(x-i))*(1-abs(y-j))*uv[i,j][axis] for i,j in cells) for axis in (0,1)]
        if math.hypot(u,v)<.10:break
        u/=math.cos(math.radians(y))
        ds=.4*sign/math.hypot(u,v)
        x,y=x+u*ds,y+v*ds
        seq.append((x,y))
    return seq
paths=[]
for x,y in uv:
    if math.floor(x)%6 or math.floor(y)%5:continue
    points=trace(x,y,-1)[::-1]+[(x,y)]+trace(x,y,1)
    if len(points)>=13:paths.append(line(points))
save('drift.json',{'drift':''.join(paths)})
print('streamlines',len(paths))
t=Transformer.from_crs(4326,3826,always_xy=True)
w,s,e,n=read(root/'regions.json')['tw']['bounds']
for k,b in banks.items():
    for o in b['items'].values():
        if b['group']=='tw':
            x,y=t.transform(*o['ll'])
            o['xy']=[round((x-w)*1000/(n-s),2),round((n-y)*1000/(n-s),2)]
        else:o['xy']=xy(*o['ll'])
save('banks.json',banks)
items=read('curriculum.json')['items']
courses=[]
for slug,i,grades,topics in [
 ('readmap',[132,133,134,142],[10,11,12],'profile landforms'),
 ('chart',[135,137,138],[10,11,12],'monthly zones potential climate'),
 ('junior',[57,61,62,65],[7,8,9],'profile monthly zones'),
 ('island',8,[5,6],'tw_ranges tw_rivers plain basin'),
 ('terrain',[61,62],[7,8,9],'tw_ranges plain basin hill shore'),
 ('taiwan', [62,67],[7,8,9],'tw_ranges tw_rivers plain basin hill shore'),
 ('local',163,[10,11,12],'tw_ranges tw_rivers plain basin hill shore'),
 ('world', [141,142],[10,11,12],'landforms river lake strait canal plates'),
 ('weather',[137,138],[10,11,12],'climate'),
 ('ocean',136,[10,11,12],'wind currents'),
 ('earth',[136,137,138,141,142],[10,11,12],'landforms river lake strait canal plates climate wind currents'),
 ('atlas', [65,81,92,96,100,104,108,112],[7,8,9],'landforms river lake strait canal climate wind currents')]:
    codes=[{key:items[j][key] for key in ['code','topic','content']} for j in (i if isinstance(i,list) else [i])]
    courses.append(dict(id=slug,grades=grades,related=codes,topics=topics.split()))
courses=courses[3:]+courses[:3]
save('courses.json',courses)
suggestions={}
for i,cid,spec in [
 (8,'island','tw_ranges:1,plain:1,tw_rivers:1'),(57,'junior','profile:1'),(61,'terrain','shore:2,plain:1,hill:1'),(62,'terrain','plain:1,basin:1,hill:1,tw_ranges:1'),
 (65,'junior','monthly:2'),(67,'taiwan','tw_rivers:3'),(132,'readmap','profile:1'),(133,'readmap','profile:1,landforms:2'),(134,'readmap','profile:2'),
 (135,'chart','monthly:2'),(136,'ocean','wind:3,currents:3'),(137,'chart','zones:2,monthly:1'),(138,'chart','potential:2,climate:3'),
 (141,'world','landforms:3,river:2'),(142,'readmap','landforms:2,profile:1'),(163,'local','tw_ranges:2,tw_rivers:2,basin:1')]:
    course=next(c for c in courses if c['id']==cid)
    suggestions[items[i]['code']]=dict(course=cid,grade=course['grades'][0],topics=spec)
save('recommendations.json',suggestions)
