"""Offline rebuild: python workshop/nature_prepare.py <folder with TW.zip and land50.json>"""
from pathlib import Path
import base64, hashlib, json, sys, zipfile, zlib
import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, shape, Point
from shapely.ops import polylabel

root=Path(__file__).parent
cache=Path(sys.argv[1])
def read(p):return json.loads(Path(p).read_text())
def write(name,d):
    (root/(name+'.json')).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
regions=read(root/'regions.json')
proj=Transformer.from_crs(4326,3826,always_xy=True)
def xy(lon,lat):
    if base=='tw':lon,lat=proj.transform(lon,lat)
    w,s,e,n=regions[base]['bounds']
    k=1000/max(e-w,n-s)
    return [round((lon-w)*k,2),round((n-lat)*k,2)]
def line(coords):
    return 'M'+' '.join('%g,%g'%tuple(xy(*p)) for p in coords)
def relief():
    grid=read('spatial/'+('tw' if base=='tw' else 'relief')+'.json')
    z=np.array(grid['rows']) if base=='tw' else np.frombuffer(zlib.decompress(base64.b64decode(grid['data'])),dtype='<i2').reshape(720,1440)
    step=grid['step']
    # Each horizontal run retains its source cell edges.
    def band(t):
        parts=[]
        for j,row in enumerate(z>=t):
            y=grid['y0']+(j-.5)*step
            for l,r in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
                a,b=grid['x0']+(np.array([l,r])-.5)*step
                parts.append(line([(a,y),(b,y),(b,y+step),(a,y+step)])+'Z')
        return ''.join(parts)
    return {'high':band(1000),'higher':band(2500)}
catalog={}
evidence={}
def save(name,title,layer,task,hint,credit,items,paths=None):
    m=regions[base]
    points={k:[label,*xy(*ll)] for k,(label,ll,ref) in items.items()}
    evidence[name]={k:dict(name=label,lonlat=ll,sourceKey=ref) for k,(label,ll,ref) in items.items()}
    catalog[name]=dict(base=base,title=title,w=m['w'],h=m['h'],points=points,
       layers=list(dict.fromkeys(['coast',layer]+[k for k in m['layers'] if k!='rivers' or base!='tw'])),required=layer,
       task=task,hint=hint,credit=credit)
    if paths:write(name,paths)

base='tw'
rows={r[0]:r for r in (l.split('\t') for l in zipfile.ZipFile(cache/'TW.zip').read('TW.txt').decode().splitlines())}
peaks={}
for code,label,summit,id in [
 ('snow','雪山山脈','大霸尖山','1667895'),('central','中央山脈','北大武山','1670702'),
 ('jade','玉山山脈','玉山','1665181'),('ali','阿里山山脈','大塔山','1667699'),('coast','海岸山脈','都蘭山','1666711')]:
    r=rows[id]
    peaks[code]=(label,[float(r[5]),float(r[4])],id+' '+summit)
save('tw_ranges','臺灣五大山脈','relief','寫出山峰所屬山脈','點為代表山峰，非山脈範圍。','山峰 GeoNames CC BY 4.0 · 高程 NOAA ETOPO 2022（60″）',peaks,relief())
streams=read('spatial/streams.json')
rivers={}
riverpaths=[]
targets=[(121.46,25.12),(120.75,24.28),(120.58,23.8),(120.32,23.15),(120.44,22.67),(121.55,23.82),(121.15,22.88),(121.4,23.48),(121.68,24.67),(121,24.81),(120.77,24.36)]
for k,name in zip('tamsui dajia zhuoshui zengwen gaoping hualien beinan xiuguluan lanyang touqian daan'.split(),'淡水河 大甲溪 濁水溪 曾文溪 高屏溪 花蓮溪 卑南溪 秀姑巒溪 蘭陽溪 頭前溪 大安溪'.split()):
    target=Point(*targets[len(rivers)])
    # Exclude homonymous streams outside the study basin.
    segments=[LineString(p) for a,p in streams if a==name
              and (k!='touqian' or 24.65<p[0][1]<24.9 and p[0][0]<121.22)
              and (k!='zhuoshui' or p[0][1]>23.6)]
    riverpaths.extend(line(g.coords) for g in segments)
    g=min(segments,key=target.distance)
    assert g.distance(target)<.08,name
    rivers[k]=(name,list(g.interpolate(g.project(target)).coords[0]),name)
save('tw_rivers','臺灣主要河川','rivers','寫出河川名稱','黑點在選錄河段，非源頭。','經濟部水利署 RIVERLIN · 選錄同名河段 · 政府資料開放授權條款第 1 版',rivers,{'rivers':''.join(riverpaths)})
base='world'
assert hashlib.sha256((cache/'land50.json').read_bytes()).hexdigest()=='33396643d8f0eed408e80bf5ca43dcdb7993f790fdc4eadae311660f8b91fe76'
features=read(cache/'land50.json')['features']
terrain={}
for row in """andes 安地斯山脈 ANDES
rockies 洛磯山脈 ROCKY MOUNTAINS
himalaya 喜馬拉雅山脈 HIMALAYAS
alps 阿爾卑斯山脈 ALPS
ural 烏拉山脈 URAL MOUNTAINS
divide 大分水嶺 GREAT DIVIDING RANGE
china 華北平原 NORTH CHINA PLAIN
plains 北美大平原 GREAT PLAINS
congo 剛果盆地 CONGO BASIN
amazon 亞馬孫盆地 AMAZON BASIN
west 澳洲西部高原 WESTERN PLATEAU
tibet 青藏高原 PLATEAU OF TIBET
ethiopia 衣索比亞高原 ETHIOPIAN HIGHLANDS
atlas 阿特拉斯山脈 ATLAS MOUNTAINS""".splitlines():
    code,label,name=row.split(' ',2)
    g=shape(next(f['geometry'] for f in features if f['properties']['NAME']==name))
    if g.geom_type=='MultiPolygon':g=max(g.geoms,key=lambda h:h.area)
    p=polylabel(g,.05)
    assert g.contains(p)
    terrain[code]=(label,list(p.coords[0]),name)
save('landforms','世界地形區','relief','寫出地形區名稱','點為區內示例，非精確分界。','定位 Natural Earth · 高程 NOAA ETOPO 2022（15′ 取樣）',terrain,relief())
lines=read('spatial/plates.geojson')['features']
plates={}
for pair,lon,lat,label in [('AF-SA',-16,-.6,'非洲／南美洲'),('AU-AN',83.4,-42.9,'澳洲／南極洲'),('PA-AN',-138,-54,'太平洋／南極洲'),('EU-IN',84,27.5,'歐亞／印度'),('NA-EU',-30.7,52,'北美洲／歐亞'),('NA-PA',-120.8,36,'北美洲／太平洋'),('NZ-PA',-109.8,-9.5,'納斯卡／太平洋'),('NZ-SA',-73,-34,'納斯卡／南美洲'),('SO-AF',31.5,-7.7,'索馬利亞／非洲'),('CA-NA',-77.8,19.6,'加勒比海／北美洲')]:
    pts=[shape(f['geometry']).interpolate(.5,normalized=True) for f in lines if '-'.join(f['properties'][i] for i in ('PlateA','PlateB'))==pair]
    p=min(pts,key=lambda a:abs(a.x-lon)+abs(a.y-lat))
    assert abs(p.x-lon)+abs(p.y-lat)<1,p
    plates[pair.lower().replace('-','_')]=(label,list(p.coords[0]),pair)
save('plates','世界板塊界線','plates','寫出兩側板塊','依 PB2002 模型，非斷層圖。','PB2002 · Peter Bird (2003) / Hugo Ahlenius, Nordpil · ODC-By 1.0',plates,{'plates':''.join(line(f['geometry']['coordinates']) for f in lines)})
obs=read(root/'observations.json')
save('currents','世界主要洋流','flow','寫出洋流名稱','箭頭為局部年平均，非流速。','NOAA Global Drifter Program · CC BY 4.0 · 洋流名為教學判讀',{k:(o['name'],[o['lon'],o['lat']],k) for k,o in obs.items()})
write('nature',catalog)
write('nature-sources',evidence)
