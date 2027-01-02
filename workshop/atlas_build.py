"""Rebuild static basemaps from the checked-in geometry. Run as python -m workshop.atlas_build."""
import json
import math
from html import escape
from pathlib import Path
from shapely import affinity
from shapely.geometry import shape, box
from shapely.ops import polylabel
from .sheet import sheet

BASE='https://hch-stack.github.io/GeoTeachAI/'
OUT=Path('outlines')
cards={}
groups={}
anchors={}


def read(name):
    return json.loads(Path(name).read_bytes())


def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))


def record(key,title,kind,svg,credit,geo=None,note='',legacy=None,grid=True):
    (OUT/'svg'/f'{key}.svg').write_text(svg)
    item=dict(id=key,title=title,kind=kind,page=BASE+'blank.html?base='+key,
              svg=BASE+'outlines/svg/'+key+'.svg',credit=credit,note=note,grid=grid)
    if geo:item['geojson']=BASE+geo
    if legacy:item['editor']=BASE+'blank.html?region='+legacy+'&mode=blank'
    cards[key]=item
    groups.setdefault(kind,[]).append(key)


def num(x):
    return f'{x:.2f}'.rstrip('0').rstrip('.')


def label(v,axis):
    v=round(v,6)
    if axis==0 and v>180:v-=360
    return f'{abs(v):.6f}'.rstrip('0').rstrip('.')+'°'+('' if v==0 or abs(v)==180 else ('WE','SN')[axis][v>0])


def ticks(lo,hi):
    unit=10**math.floor(math.log10((hi-lo)/4))
    step=next(m*unit for m in [1,2,2.5,5,10] if m*unit>=(hi-lo)/6)
    return [i*step for i in range(math.ceil(lo/step),math.floor(hi/step)+1)]


def render(key,title,features,credit,kind,geo,note='',legacy=None):
    topo=key=='yushan'
    geoms=[shape(f['geometry']) for f in features]
    # Wrap islands across the antimeridian together, never displace individual vertices.
    parts=[]
    for g in geoms:
        if not topo and g.bounds[2]-g.bounds[0]>280 and key!='ATA':
            split=[affinity.translate(p,xoff=360) if p.bounds[2]<=0 else p for p in g.geoms]
            if max(p.bounds[2] for p in split)-min(p.bounds[0] for p in split)<g.bounds[2]-g.bounds[0]:
                from shapely.geometry import MultiPolygon
                g=MultiPolygon(split)
        if kind in ('county','town','taiwan'):
            g=g.intersection(box(117.9,21.7,122.3,26.6))
        if g.is_empty:raise ValueError(key)
        parts.append(g)
    cropped=any(a.area>b.area+1e-10 for a,b in zip(geoms,parts)) if kind in ('county','town','taiwan') else False
    if cropped:note='圖面僅含 117.9°–122.3°E、21.7°–26.6°N 內的島嶼。完整範圍見 GeoJSON。'
    w,s,e,n=[fn(g.bounds[i] for g in parts) for i,fn in enumerate([min,min,max,max])]
    ratio=math.cos(math.radians((s+n)/2))
    width,height=(e-w)*ratio,n-s
    W,H=(900,1000) if height>width*1.1 else (1100,820)
    if topo:W,H=1000,1000
    scale=min((W-172)/width,(H-204)/height)
    def xy(x,y):
        return W/2+16+(x-(w+e)/2)*scale*ratio,H/2-6+((s+n)/2-y)*scale
    def path(coords):
        return 'M'+' '.join(num(u)+','+num(v) for u,v in (xy(x,y) for x,y in coords))
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Noto Sans TC,Microsoft JhengHei,sans-serif" stroke-linejoin="round">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text id="map-title" x="38" y="49" font-size="26" font-weight="700">{escape(title)}</text>',
         f'<text x="{W-40}" y="49" font-size="18" text-anchor="end">北 ↑</text>']
    labels=[]
    for f,g in zip(features,parts):
        if topo:
            z=f['properties']['elev_m']
            ds=''.join(path(l.coords) for l in g.geoms)
            out.append(f'<path data-height="{z}" d="{ds}" fill="none" stroke="#222" stroke-width="{1.7 if z%500==0 else .65}"/>')
            if z%500==0:
                for line in sorted(g.geoms,key=lambda l:-l.length):
                    if line.length*scale<82:break
                    pt=line.interpolate(.46,normalized=True)
                    x,y=xy(pt.x,pt.y)
                    if all(math.hypot(x-a,y-b)>62 for a,b,_ in labels):
                        labels.append((x,y,z))
                        break
            continue
        code=f['properties']['code']
        polygons=list(getattr(g,'geoms',[g]))
        largest=max(polygons,key=lambda p:p.area)
        center=polylabel(largest,tolerance=max(e-w,n-s)*.001)
        cx,cy=xy(center.x,center.y)
        if len(features)>1:anchors.setdefault(key,{})[code]=[round(cx,2),round(cy,2)]
        rings=[r for p in polygons for r in (p.exterior,*p.interiors)]
        d=''.join(path(r.coords)+'Z' for r in rings)
        sw=.85 if len(features)>60 else 1.3 if len(features)>1 else 2
        out.append(f'<path data-code="{code}" d="{d}" stroke="#202020" stroke-width="{sw}" fill="#fff" fill-rule="evenodd"/>')
    x0,y0=xy(w,n)
    x1,y1=xy(e,s)
    out.append('<g class="graticule" font-size="16" fill="#444">')
    for i,(low,high) in enumerate(((w,e),(s,n))):
        positions=ticks(low,high)
        gap=scale*(ratio if i==0 else 1)*(positions[1]-positions[0])
        stride=max(1,math.ceil((92 if i==0 else 24)/gap))
        for tick in positions[::stride]:
            x,y=xy(tick,tick)
            if i==0:line,tx,ty,align=f'M{x:.2f},{y0-10:.2f}V{y1+10:.2f}',x,y1+32,'middle'
            else:line,tx,ty,align=f'M{x0-10:.2f},{y:.2f}H{x1+10:.2f}',x0-16,y+5,'end'
            out.append(f'<path d="{line}" fill="none" stroke="#777" stroke-width=".85" stroke-dasharray="5 5"/><text x="{tx:.2f}" y="{ty:.2f}" text-anchor="{align}">{label(tick,i)}</text>')
    out.append('</g>')
    if topo:
        out.append('<g id="heights" text-anchor="middle" stroke="white" stroke-width="5" paint-order="stroke" font-size="16">')
        for x,y,z in labels:out.append(f'<text x="{x:.1f}" y="{y:.1f}">{z}</text>')
        out.append('</g>')
        out.append(f'<text x="35" y="{H-52}" font-size="15">等高距 100 公尺 · 每 500 公尺加粗 · 半徑 10 公里 · 僅供地形判讀</text>')
    elif cropped:out.append(f'<text x="35" y="{H-52}" font-size="14">部分遠離島嶼未顯示 · 東經 117.9°–122.3°、北緯 21.7°–26.6° 範圍內</text>')
    out.append(f'<text x="35" y="{H-24}" font-size="13">{escape(credit)}</text><text x="{W-35}" y="{H-24}" font-size="13" text-anchor="end">GeoTeachAI</text></svg>')
    record(key,title,kind,''.join(out),credit,geo,note,legacy)


def taiwan_grid(bounds,transform):
    """Project geographic ticks onto the original TWD97 / TM2 zone 121 sheet."""
    from pyproj import Transformer
    from shapely.geometry import LineString
    project=Transformer.from_crs(4326,3826,always_xy=True).transform
    w,s,e,n=bounds
    dx,dy,scale=transform
    f=scale*1000/(n-s)
    chunks=['<g class="graticule" font-size="12" fill="#444">']
    for axis,values in enumerate(([120.5,121,121.5],[22,22.5,23,23.5,24,24.5,25])):
        for v in values:
            points=[project(v,21+i/20) if not axis else project(119+i/20,v) for i in range(101)]
            line=LineString(points).intersection(box(w,s,e,n))
            pts=[(dx+(x-w)*f,dy+(n-y)*f) for x,y in line.coords]
            x,y=pts[0]
            d='M'+' '.join(num(i)+','+num(j) for i,j in pts)
            chunks.append(f'<path d="{d}" fill="none" stroke="#777" stroke-width=".8" stroke-dasharray="4 4"/>')
            tx,ty,anchor=(x-4,y+4,'end') if axis else (x,y+16,'middle')
            chunks.append(f'<text x="{num(tx)}" y="{num(ty)}" text-anchor="{anchor}">{label(v,axis)}</text>')
    return ''.join(chunks)+'</g>'


def regional():
    regions=read('workshop/regions.json')
    nature=read('workshop/nature.json')
    for k,m in {**regions,**nature}.items():
        base=m.get('base',k)
        data={**read('workshop/'+base+'.json'),**regions[base],**m}
        if k in nature:
            if k=='currents':data['flow']=read('workshop/observations.json')
            else:data['paths'].update(read('workshop/'+k+'.json'))
        layers=[v for v in ('coast','borders','grid',m.get('required')) if v in m['layers']]
        q=dict(region=k,box=[0,0,m['w'],m['h']],pool=list(m['points'])[:1],layers=layers,n=1,
               draw='fixed',seed='42',form='A',pair=False,mode='blank',plain=True,labels='abc',
               custom='',layout='map',style='bw',title=True,crop=False,notes=[],moves={},legend=True)
        result=sheet(data,q)
        svg=result['svg']
        if k=='currents':svg=Path('standard/ocean/drifters-bw.svg').read_text()
        if base=='tw':
            svg=svg[:-6]+taiwan_grid(data['bounds'],result['transform'])+'</svg>'
        title={'tw_ranges':'臺灣本島高程分帶','tw_rivers':'臺灣本島主要河段','landforms':'世界高程分帶'}.get(k,m['title'])
        svg=svg.replace(m['title'],title)
        credit=m.get('credit','內政部地政司 2025-10-31' if base=='tw' else 'Natural Earth 1:50m')
        note={'tw_ranges':'高程分帶供判讀山地分布，不代表山脈範圍。','tw_rivers':'選錄河段，非完整河網。','currents':'局部平均流向，箭頭不代表流速。','landforms':'分帶取自高程格網，不代表地形區界線。','tw':'僅含本島，完整縣市請選全臺縣市界。'}.get(k,m.get('hint',''))
        record(k,title,'region',svg,credit,note=note,legacy=k,grid=base=='tw' or 'grid' in layers)


def generate():
    layers=read('gis/index.json')['layers']
    world=read('gis/world.geojson')['features']
    names=read('geo/world-tw.json')
    town=read('gis/town.geojson')['features']
    county=read('gis/county.geojson')['features']
    tw='內政部地政司 · 2025-10-31 村里界合併簡化 · 政府資料開放授權條款第 1 版'
    ne='Natural Earth 1:50m v5.1.1 · 公眾領域 · 界線依原圖資，僅供定位'
    render('tw-town','臺灣鄉鎮市區界',town,tw,'taiwan','gis/town.geojson')
    render('tw-county','臺灣縣市界',county,tw,'taiwan','gis/county.geojson')
    contours=read('outlines/geo/yushan.geojson')
    render('yushan','玉山周邊等高線',contours['features'],'Mapzen Skadi · SRTM data courtesy of the U.S. Geological Survey · GeoNames CC BY 4.0','terrain','outlines/geo/yushan.geojson','中心取 GeoNames 玉山定位點。地形示意，不供登山導航。')
    for group,items in [('country',world),('county',county),('town',town)]:
        for feature in items:
            code=feature['properties']['code']
            key=code if group=='country' else group+'-'+code
            subset=[f for f in town if f['properties']['code'].startswith(code)] if group=='county' else [feature]
            title=names[code] if group=='country' else feature['properties']['name']
            if group=='country':feature['properties']['name_zh_tw']=title
            path='geo/'+key+'.geojson'
            src=layers['world' if group=='country' else 'town']
            save(path,dict(type='FeatureCollection',metadata={k:src[k] for k in ('source','credit','url','limit')},features=subset))
            render(key,title,subset,ne if group=='country' else tw,group,'outlines/'+path,
                   '含跨海區域時請放大 SVG。界線依 Natural Earth 圖資呈現。' if group=='country' else '',
                   'town_'+code if group=='county' else None)
    regional()
    save('anchors.json',anchors)
    save('index.json',dict(instructions=BASE+'outlines/start.txt',courses=BASE+'outlines/courses.json',
                           crs='OGC:CRS84',groups=groups,cards=cards))
    for kind,keys in groups.items():
        (OUT/(kind+'.txt')).write_text('\n'.join(k+' '+cards[k]['title'] for k in keys)+'\n')
    print({k:len(v) for k,v in groups.items()})


if __name__=='__main__':
    generate()
