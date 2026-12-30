"""Offline only. Run from repository root with shapely and pyproj."""
import json,math,hashlib,sys
from pathlib import Path
from shapely.geometry import shape,Polygon,box,LineString
from shapely.ops import unary_union,polylabel
from pyproj import Transformer
from urllib.request import urlopen

root=Path('workshop')
def ne(k):
    filename='ne_50m_'+k+'.geojson'
    link='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/'+filename
    data=urlopen(link,timeout=90).read()
    print(filename,hashlib.sha256(data).hexdigest())
    return json.loads(data)['features']

regions={
 'sea':('東南亞',(90,-12,142,29),'Hanoi 河內 Bangkok 曼谷 Manila 馬尼拉 Singapore 新加坡 Jakarta 雅加達 Kuala_Lumpur 吉隆坡 Phnom_Penh 金邊 Vientiane 永珍 Naypyidaw 奈比多 Dili 狄力 Bandar_Seri_Begawan 斯里巴加灣 Chiang_Mai 清邁 Cebu 宿霧 Da_Nang 峴港 Surabaya 泗水'),
 'east':('東亞',(94,18,149,54),'Tokyo 東京 Taipei 臺北 Shanghai 上海 Seoul 首爾 Beijing 北京 Osaka 大阪 Hong_Kong 香港 Busan 釜山 Sapporo 札幌 Guangzhou 廣州'),
 'south':('南亞',(60,3,98,38),'Mumbai 孟買 Dhaka 達卡 Kathmandu 加德滿都 Karachi 喀拉蚩 Colombo 可倫坡 Kolkata 加爾各答 Chennai 清奈 Islamabad 伊斯蘭馬巴德 Lahore 拉合爾 Thimphu 廷布'),
 'europe':('歐洲',(-14,33,43,72),'London 倫敦 Paris 巴黎 Rome 羅馬 Madrid 馬德里 Berlin 柏林 Vienna 維也納 Athens 雅典 Warsaw 華沙 Stockholm 斯德哥爾摩 Lisbon 里斯本 Amsterdam 阿姆斯特丹 Helsinki 赫爾辛基'),
 'africa':('非洲',(-24,-38,55,40),'Cairo 開羅 Lagos 拉哥斯 Nairobi 奈洛比 Cape_Town 開普敦 Addis_Ababa 阿迪斯阿貝巴 Dakar 達卡爾 Accra 阿克拉 Casablanca 卡薩布蘭卡 Johannesburg 約翰尼斯堡 Kinshasa 金夏沙'),
 'na':('北美洲',(-170,6,-50,78),'Vancouver 溫哥華 Toronto 多倫多 Mexico_City 墨西哥市 New_York 紐約 Los_Angeles 洛杉磯 Chicago 芝加哥 Miami 邁阿密 Seattle 西雅圖 Houston 休士頓 Ottawa 渥太華'),
 'sa':('南美洲',(-85,-57,-30,15),'Lima 利馬 Buenos_Aires 布宜諾斯艾利斯 Santiago 聖地牙哥 Bogota 波哥大 Rio_de_Janeiro 里約熱內盧 São_Paulo 聖保羅 Quito 基多 Montevideo 蒙特維多 Caracas 卡拉卡斯 Manaus 瑪瑙斯'),
 'oceania':('澳洲與紐西蘭',(108,-50,180,-8),'Sydney 雪梨 Auckland 奧克蘭 Melbourne 墨爾本 Perth 伯斯 Brisbane 布里斯本 Wellington 威靈頓 Adelaide 阿德雷德 Canberra 坎培拉 Darwin 達爾文 Christchurch 基督城'),
 'world':('世界',(-180,-90,180,90),'London 倫敦 Cairo 開羅 Tokyo 東京 Sydney 雪梨 New_York 紐約 Lima 利馬 Cape_Town 開普敦 Singapore 新加坡 Vancouver 溫哥華 Buenos_Aires 布宜諾斯艾利斯 Beijing 北京 Mumbai 孟買 Moscow 莫斯科 Paris 巴黎 Nairobi 奈洛比 Toronto 多倫多 Taipei 臺北 Jakarta 雅加達 Mexico_City 墨西哥市 Auckland 奧克蘭')}
def pieces(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        yield g.exterior
        yield from g.interiors
    elif g.geom_type in ('LineString','LinearRing'):yield g
    elif hasattr(g,'geoms'):
        for obj in g.geoms:yield from pieces(obj)

index={}
def save(k,title,bounds,pts,layers,ratio=1):
    w,s,e,n=bounds
    width=(e-w)*ratio
    scale=1000/max(width,n-s)
    def xy(x,y):return [round((x-w)*scale*ratio,2),round((n-y)*scale,2)]
    def path(obj):
        return ''.join('M'+' '.join('%g,%g'%tuple(xy(*p)) for p in line.coords) for line in pieces(obj.simplify(.23/scale,preserve_topology=True)))
    meta=dict(title=title,w=round(width*scale,2),h=round((n-s)*scale,2),points={a:[name,*xy(x,y)] for a,(name,x,y) in pts.items()},layers=list(layers)[1:])
    index[k]=dict(meta,bounds=bounds)
    (root/(k+'.json')).write_text(json.dumps(dict(meta,paths={a:path(v) for a,v in layers.items()}),ensure_ascii=False,separators=(',',':')))
    print(k,len(pts),flush=True)

tw={}
for k,name,_,rings in json.loads(Path('geo/county.json').read_text()):
    if name in ['澎湖縣','金門縣','連江縣']:continue
    polygons=[Polygon([(x,-y) for x,y in r]).buffer(0) for r in rings if len(r)>=4]
    p=max(polygons,key=lambda x:x.area)
    for hole in polygons:
        if hole!=p and p.contains(hole):p=p.difference(hole)
    tw[k]=name,p
main=unary_union([p for _,p in tw.values()])
boundary=unary_union([p.boundary for _,p in tw.values()]).difference(main.boundary)
order=['10002','10005','10008','10015','10013']
places={}
for k in dict.fromkeys(order+list(tw)):
    name,p=tw[k]
    pt=polylabel(p,tolerance=40)
    assert p.contains(pt)
    places[k]=(name,pt.x,pt.y)
proj=Transformer.from_crs(4326,3826,always_xy=True)
tr=LineString([proj.transform(119+i/40,23.5) for i in range(145)]).intersection(box(*main.bounds))
names='淡水河 大甲溪 濁水溪 曾文溪 高屏溪 花蓮溪 卑南溪 秀姑巒溪 蘭陽溪 頭前溪 大安溪'.split()
streams=json.loads(Path('spatial/streams.json').read_text())
assert all(any(a==name for a,_ in streams) for name in names)
river=unary_union([LineString([proj.transform(x,y) for x,y in p]) for a,p in streams if a in names]).intersection(main)
save('tw','臺灣本島',main.bounds,places,dict(land=main,coast=main.boundary,borders=boundary,tropic=tr,rivers=river))
cities=ne('populated_places')
lands=[shape(f['geometry']) for f in ne('admin_0_countries')]
water=[shape(f['geometry']) for f in ne('rivers_lake_centerlines') if f['properties']['featurecla']=='River']
land=unary_union(lands)
borders=unary_union([g.boundary for g in lands]).difference(land.boundary)
for code,(title,bounds,names) in regions.items():
    w,s,e,n=bounds
    frame=box(*bounds)
    pts={}
    for en,zh in zip(*[iter(names.split())]*2):
        rows=[f for f in cities if f['properties']['NAME']==('Ōsaka' if en=='Osaka' else en.replace('_',' ')) and frame.contains(shape(f['geometry']))]
        assert rows,en
        feature=max(rows,key=lambda f:f['properties']['POP_MAX'])
        pts[en.lower()]=(zh,*feature['geometry']['coordinates'])
    layers=dict(land=land.intersection(frame),coast=land.boundary.intersection(frame),borders=borders.intersection(frame),rivers=unary_union([a.intersection(frame) for a in water]))
    if s<0<n:layers['equator']=LineString([(w,0),(e,0)])
    lines=[LineString([(x,s),(x,n)]) for x in range(-180,180,10) if w<x<e]+[LineString([(w,y),(e,y)]) for y in range(-90,90,10) if s<y<n]
    layers['grid']=unary_union(lines)
    save(code,title,bounds,pts,layers,math.cos(math.radians((n+s)/2)))
(root/'regions.json').write_text(json.dumps(index,ensure_ascii=False,indent=1))
