"""Use the same WGS84 features for browser SVG and GeoJSON. No expression evaluation."""
import asyncio
import json
import math
import io
import re
import hashlib
from html import escape
from shapely.geometry import shape, box, Polygon, mapping, LineString
from shapely import make_valid, union_all, line_merge

BASE='https://hch-stack.github.io/GeoTeachAI/'
TILES='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'
ATTR='https://github.com/tilezen/joerd/blob/master/docs/attribution.md'
LAYERS={'等高線':('','#975426',1), '河川':('','#0b71ab',1.7),
        '板塊界線':('10 3 2 3','#892659',2.5),'國界':('','#232e38',2.2),
        '縣市界':('8 3','#374533',2),'鄉鎮界':('3 3','#54625c',1.1),
        '城市':('','#81252b',0),'臺鐵車站':('','#444092',0),'氣象站':('','#0d6e50',0)}
FILES={'板塊界線':'plates','國界':'world','縣市界':'county','鄉鎮界':'town',
       '臺鐵車站':'tw-rail','氣象站':'tw-weather'}
def require(condition,message):
    if not condition:raise ValueError(message)

def circle(lon,lat,km):
    from pyproj import Geod
    require(-180<=lon<=180 and -85<=lat<=85 and 1<=km<=500,'中心或半徑超出範圍。半徑限 1 至 500 公里。')
    geod=Geod(ellps='WGS84')
    coords=[geod.fwd(lon,lat,i/2,km*1000)[:2] for i in range(720)]
    return Polygon(coords)

def validate(bounds):
    w,s,e,n=bounds
    require(-180<=w<e<=180 and e-w<=180 and -85<=s<n<=85,'範圍限南北緯 85° 以內、經度跨度 180° 以內，不可跨日界線。')
    require(min(e-w,n-s)>=.001,'範圍太小，請放大到至少 0.001 度。')

def plan(bounds):
    # Include one pixel of overlap so the outermost isolines can reach the frame.
    w,s,e,n=bounds
    validate(bounds)
    for z in range(12,0,-1):
        size=2**z
        def x(lon):return (lon+180)*size/360
        def y(lat):return size*(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
        left=math.floor(x(w)-1/256)
        right=math.floor(x(e)+1/256)
        top=math.floor(y(n)-1/256)
        bottom=math.floor(y(s)+1/256)
        if (right-left+1)*(bottom-top+1)<=20:
            return z,left,top,right,bottom
    raise ValueError('請縮小高程範圍。')

def decode(data):
    import numpy as np
    from PIL import Image
    im=Image.open(io.BytesIO(data))
    require(im.format=='PNG' and im.size==(256,256),'高程分區尺寸不符。')
    a=np.asarray(im.convert('RGBA'),dtype=np.float64)
    require((a[:,:,3]==255).all(),'高程分區含透明缺值。')
    return a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768

async def terrain(mask,interval,fetch,report):
    import numpy as np
    import contourpy
    require(isinstance(interval,int) and 10<=interval<=2000,'等高距限 10 至 2,000 公尺的整數。')
    z,left,top,right,bottom=plan(mask.bounds)
    n=2**z
    dx=40075016.686*math.cos(math.radians((mask.bounds[1]+mask.bounds[3])/2))/(256*n)
    require(dx<=max(80,interval*15),'此範圍的高程格網太粗，請縮小範圍或加大等高距。')
    coords=[(i,j) for j in range(top,bottom+1) for i in range(left,right+1)]
    urls=[TILES+f'{z}/{i%n}/{j}.png' for i,j in coords]
    a=np.empty((256*(bottom-top+1),256*(right-left+1)))
    hashes=[]
    for offset in range(0,len(urls),4):
        report(f'讀取高程分區 {offset+1}–{min(len(urls),offset+4)} / {len(urls)}')
        data=await asyncio.gather(*(fetch(u) for u in urls[offset:offset+4]))
        for index,buf in enumerate(data,offset):
            i,j=coords[index]
            r,c=256*(j-top),256*(i-left)
            a[r:r+256,c:c+256]=decode(buf)
            hashes.append(hashlib.sha256(buf).hexdigest())
    require(a.min()>=-12000 and a.max()<=9300,'高程分區含不合理數值。')
    xs=(np.arange(a.shape[1])+left*256+.5)*360/(n*256)-180
    ys=np.degrees(np.arctan(np.sinh(math.pi*(1-2*(np.arange(a.shape[0])+top*256+.5)/(n*256)))))
    w,s,e,t=mask.bounds
    i=max(0,np.searchsorted(xs,w)-1); j=np.searchsorted(xs,e)+1
    k=max(0,np.searchsorted(-ys,-t)-1); l=np.searchsorted(-ys,-s)+1
    a=a[k:l,i:j]
    levels=range(max(interval,(math.floor(a.min()/interval)+1)*interval),math.ceil(a.max()),interval)
    require(len(levels)<=240,'等高線過密，請加大等高距或縮小範圍。')
    gen=contourpy.contour_generator(x=xs[i:j],y=ys[k:l],z=a,line_type='Separate')
    lines=[]
    vertices=0
    report('在 Python 中內插等高線並裁切範圍…')
    for level in levels:
        for arr in gen.lines(level):
            if len(arr)<2:continue
            for line in flatten(LineString(arr).intersection(mask),'LineString'):
                if line.length==0:continue
                vertices+=len(line.coords)
                require(vertices<=190000,'等高線資料過密，請加大等高距或縮小範圍。')
                lines.append((line,dict(elev_m=level)))
    return lines,dict(urls=urls,sha256=hashes,zoom=z,center_pixel_m=round(dx,1),
                      attribution=ATTR,method='Mapzen Terrarium, pixel centers, contourpy, positive levels only')

def flatten(g,kind):
    if g.is_empty:return
    if g.geom_type==kind:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from flatten(p,kind)

def layer_file(name,local):
    if name=='河川':return 'tw-streams' if local else 'world-rivers'
    if name=='城市':return 'tw-places' if local else 'world-cities'
    return FILES[name]

def clipped(rows,mask,layer):
    w,s,e,n=mask.bounds
    for f in rows:
        g=shape(f['geometry'])
        a,b,c,d=g.bounds
        if c<w or a>e or d<s or b>n:continue
        boundary='Polygon' in g.geom_type
        if boundary:g=g.boundary
        if layer=='板塊界線' and c-a>180:
            # Split a wrap at the antimeridian to avoid drawing across the map.
            parts=[]
            for x,y in g.coords:
                if parts and abs(parts[-1][-1][0]-x)>180:parts.append([])
                if not parts:parts.append([])
                parts[-1].append((x,y))
            pieces=[LineString(p) for p in parts if len(p)>1]
        else:pieces=[g]
        for piece in pieces:
            kind='Point' if piece.geom_type=='Point' else 'LineString'
            clipped_geom=piece.intersection(mask)
            if boundary:clipped_geom=line_merge(clipped_geom)
            for part in flatten(clipped_geom,kind):
                if kind=='Point' or part.length>0:yield part,f['properties']

async def build(q,fetch,report=lambda msg:None):
    layers=q['layers']
    require(layers and all(k in LAYERS for k in layers),'請選擇支援的圖層。')
    meta=dict(request=q,order='WGS84 longitude, latitude',sources={})
    if 'center' in q:
        mask=circle(*q['xy'],q['radius'])
    elif 'bbox' in q:
        validate(q['bbox'])
        mask=box(*q['bbox'])
    else:
        key=q['area']
        require(re.fullmatch(r'_?[A-Z]{3}|county-[0-9]{5}|town-[0-9]{8}|tw-county',key),'不支援的行政區。')
        path='gis/county.geojson' if key=='tw-county' else 'outlines/geo/'+key+'.geojson'
        buf=await fetch(BASE+path)
        region=json.loads(buf)
        if key=='tw-county':
            meta['boundary']=json.loads(await fetch(BASE+'gis/index.json'))['layers']['county']
            require(hashlib.sha256(buf).hexdigest()==meta['boundary']['sha256'],'縣市界與版本不符。')
        else:
            meta['boundary']=dict(url=BASE+path,sha256=hashlib.sha256(buf).hexdigest(),
                                  **{k:v for k,v in region['metadata'].items() if k!='url'})
        gs=[shape(f['geometry']) for f in region['features']]
        mask=union_all([p for g in gs for p in flatten(g if g.is_valid else make_valid(g),'Polygon')])
    validate(mask.bounds)
    w,s,e,n=mask.bounds
    local=q.get('area','').startswith(('town-','county-','tw-')) or (w>=117 and e<=123 and s>=21 and n<=27)
    meta['local']=local
    meta['bounds']=list(mask.bounds)
    pack,missing={},[]
    if any(k!='等高線' for k in layers):
        catalog=json.loads(await fetch(BASE+'gis/index.json'))['layers']
    for key in layers:
        report('正在裁切'+key+'…')
        if key=='等高線':
            lines,info=await terrain(mask,q['interval'],fetch,report)
            meta['sources'][key]=info
        else:
            codes=['tw-rivers','tw-streams'] if local and key=='河川' else [layer_file(key,local)]
            lines=[]
            seen=set()
            for code in codes:
                if code=='plates':
                    info=json.loads(await fetch(BASE+'spatial/layers.json'))[code]
                    path='spatial/plates.geojson'
                else:
                    info=catalog[code]
                    path='gis/'+code+'.geojson'
                buf=await fetch(BASE+path)
                require(hashlib.sha256(buf).hexdigest()==info['sha256'],'圖資版本與索引不一致，請重新載入。')
                meta['sources'][key if len(codes)==1 else info['title']]={**info,'url':BASE+path}
                features=json.loads(buf)['features']
                if key=='鄉鎮界' and q.get('area','').startswith('county-'):
                    features=[f for f in features if f['properties']['code'].startswith(q['area'][7:])]
                for part,props in clipped(features,mask,key):
                    if key=='河川':
                        fingerprint=part.normalize().wkb
                        if fingerprint in seen:continue
                        seen.add(fingerprint)
                    lines.append((part,{**props,'source_file':path}))
        if not lines:missing.append(key)
        else:pack[key]=lines
    require(pack,'所選圖層在此範圍沒有可畫的資料。選錄圖層可能缺少小範圍細節，不能推論當地沒有該地物。請更換圖層、縮小等高距或調整範圍。')
    meta['empty']=missing
    features=[dict(type='Feature',geometry=mapping(mask),properties=dict(layer='研究範圍'))]
    for key,rows in pack.items():
        features.extend(dict(type='Feature',geometry=mapping(g),properties={**props,'layer':key}) for g,props in rows)
    report('產生 SVG 與 GeoJSON…')
    svg=render(mask,pack,meta)
    return dict(svg=svg,meta=meta,geo=json.dumps(dict(type='FeatureCollection',metadata=meta,features=features),ensure_ascii=False,separators=(',',':')))

def ticks(a,b,pixels,min_spacing):
    raw=(b-a)/max(2,min(6,pixels/min_spacing))
    unit=10**math.floor(math.log10(raw))
    step=next(v*unit for v in (1,2,2.5,5,10) if v*unit>=raw)
    return [i*step for i in range(math.ceil(a/step),math.floor(b/step)+1)]

def render(mask,pack,meta):
    q=meta['request']
    w,s,e,n=mask.bounds
    ratio=math.cos(math.radians((n+s)/2))
    scale=min(850/((e-w)*ratio),670/(n-s))
    def pos(x,y):return 525+(x-(w+e)/2)*scale*ratio,428+((n+s)/2-y)*scale
    def path(coords):return 'M'+' '.join('%.2f,%.2f'%pos(x,y) for x,y in coords)
    def text(x,y,t,sz=16,align='start'):
        return f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{align}" font-size="{sz}">{escape(str(t))}</text>'
    title=escape(q['name'])
    if 'bbox' in q:title='西、南、東、北  '+' / '.join(f'{v:.4f}' for v in q['bbox'])
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="1030" viewBox="0 0 1020 1030" font-family="Noto Sans TC,Microsoft JhengHei,sans-serif" stroke-linejoin="round">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text id="map-title" x="42" y="48" font-size="26" font-weight="700">{title}</text>',text(965,48,'北 ↑',18,'end')]
    outer=''.join(path(r.coords)+'Z' for g in flatten(mask,'Polygon') for r in (g.exterior,*g.interiors))
    out.append(f'<path d="{outer}" fill="#fff" stroke="#333" stroke-width="1.6" fill-rule="evenodd"/>')
    x0,y0=pos(w,n);x1,y1=pos(e,s)
    out.append('<g class="graticule" fill="#454545">')
    for axis,(a,b,size) in enumerate([(w,e,x1-x0),(s,n,y1-y0)]):
        positions=ticks(a,b,size,110 if axis==0 else 44)
        stride=1 if len(positions)<2 else max(1,math.ceil((92 if axis==0 else 26)*(b-a)/(size*(positions[1]-positions[0]))))
        for v in positions[::stride]:
            x,y=pos(v,v)
            line=f'M{x:.2f},{y0:.2f} V{y1:.2f}' if not axis else f'M{x0:.2f},{y:.2f} H{x1:.2f}'
            out.append(f'<path d="{line}" stroke="#999" stroke-width=".75" stroke-dasharray="4 4"/>')
            label=f'{abs(v):.6f}'.rstrip('0').rstrip('.')+'°'+('' if abs(v) in (0,180) else ('WE','SN')[axis][v>0])
            out.append(text(x0-7,y+5,label,14,'end') if axis else text(x,y1+26,label,14,'middle'))
    out.append('</g>')
    def symbol(key,x,y):
        if key=='氣象站':return f'<path d="M{x-5},{y+4}l5,-9 5,9Z" fill="white" stroke="currentColor" stroke-width="2"/>'
        if key=='臺鐵車站':return f'<rect x="{x-4}" y="{y-4}" width="8" height="8" stroke="white" fill="currentColor"/>'
        return f'<circle cx="{x}" cy="{y}" r="5" stroke="white" fill="currentColor"/>'
    labels=[]
    legend=[]
    for key,(dash,color,width) in LAYERS.items():
        if key not in pack:continue
        style=f'stroke="currentColor" fill="none" stroke-dasharray="{dash or "none"}"'
        group=f'<g color="#151515" data-ink="{color}">'
        out.append(group)
        for g,props in pack[key]:
            if not width:
                out.append(symbol(key,*[round(v,2) for v in pos(g.x,g.y)]))
                continue
            major=key=='等高線' and props['elev_m']%(5*q['interval'])==0
            sw=(1.65 if major else .68) if key=='等高線' else width
            out.append(f'<path d="{path(g.coords)}" {style} stroke-width="{sw}"/>')
            if major and g.length*scale>115 and len(labels)<20:
                pt=g.interpolate(.5,normalized=True)
                x,y=pos(pt.x,pt.y)
                if all(math.hypot(x-a,y-b)>100 for a,b,_ in labels):labels.append((x,y,props['elev_m']))
        out.append('</g>')
        x=45+(len(legend)%5)*187
        y=828+(len(legend)//5)*32
        icon=f'<path d="M{x},{y}h36" {style} stroke-width="{width}"/>' if width else symbol(key,x+18,y)
        legend.append(group+icon+text(x+45,y+5,key)+'</g>')
    out.append('<g id="map-legend">'+''.join(legend)+'</g>')
    out.append('<g id="heights" stroke="white" stroke-width="4" paint-order="stroke">'+''.join(text(x,y,z,15,'middle') for x,y,z in labels)+'</g>')
    if '等高線' in pack:
        out.append(text(42,895,f"等高距 {q['interval']} 公尺，每 {5*q['interval']} 公尺加粗。僅繪正高程，地形示意，請勿用於導航。",15))
    caution='河川、城市僅選錄部分資料。' if '河川' in pack or '城市' in pack else ''
    if meta['empty']:caution+='此範圍查無可畫資料：'+'、'.join(meta['empty'])
    if caution:out.append(text(42,919,caution,14))
    credits=[]
    for src in [meta.get('boundary',{})]+list(meta['sources'].values()):
        credit=src.get('credit','').split(' https:')[0]
        if credit and credit not in credits:credits.append(credit)
    if 'center_source' in q:credits.append(q['center_source'].split(' https:')[0])
    if '等高線' in pack:credits.append('Mapzen · USGS 及各地形提供者，完整署名見下方網址')
    rows=['']
    for c in dict.fromkeys(credits):
        if len(rows[-1])+len(c)>68:rows.append('')
        rows[-1]+= (' · ' if rows[-1] else '')+c
    for i,row in enumerate(rows):out.append(text(42,944+i*17,row,12))
    out.append(text(42,1012,'GeoTeachAI  ·  hch-stack.github.io/GeoTeachAI/outlines/compose.txt  ·  WGS84 經緯度，僅供教學',13))
    return ''.join(out)+'</svg>'

async def browser(raw):
    from pyodide.http import pyfetch
    from js import postMessage
    async def fetch(url):
        response=await pyfetch(url)
        require(response.ok,'圖資下載失敗，請稍後重試。')
        return await response.bytes()
    def status(s):postMessage(json.dumps({'progress':s}))
    result=await build(json.loads(raw),fetch,status)
    return json.dumps(result,ensure_ascii=False)
