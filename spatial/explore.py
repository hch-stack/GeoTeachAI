"""Offline geographic window analysis. No third party Python dependencies."""
import array,base64,hashlib,json,math,sys,zlib
from html import escape
from pathlib import Path
from functools import lru_cache
if __package__:from .fieldwork import terrain as sample,river,gradient,detail,TERRAIN_CREDIT
else:from fieldwork import terrain as sample,river,gradient,detail,TERRAIN_CREDIT
ROOT=Path(__file__).parent
spec={}
for file in ['layers.json','atlas.json','local.json','cross31.json','rain31.json']:
    spec.update(json.loads((ROOT/file).read_bytes()))
colors={'rain':'#255ea3','auto':'#853719','ground':'#612854','sample':'#343b33','coasts':'#32474c','rivers':'#366cce','streams':'#1759ae','plates':'#aa2764',
        'quakes':'#b93615','volcano':'#601775','stations':'#044139','climate':'#172283'}
palette=['#a5cce0','#e3f0f3','#eef3d7','#bed6a3','#95ba89','#e6c386','#ac7956','#e9dcce']
bins=[0,1,100,500,1000,2000,3500]

@lru_cache(None)
def load(k):
    m=spec[k]
    raw=(ROOT/m['file']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=m['sha256']:
        raise ValueError('資料版本不符，請重新載入')
    data=json.loads(raw)
    if k in ('surface','relief'):
        a=array.array('h')
        a.frombytes(zlib.decompress(base64.b64decode(data.pop('data'))))
        if sys.byteorder!='little':a.byteswap()
        assert len(a)==data['width']*data['height']
        data['values']=a
    return data

def paths(k):
    if k=='streams':
        for name,line in load(k):yield line
    else:
        for f in load(k)['features']:
            g=f['geometry']
            if g['type']=='LineString':yield g['coordinates']
            else:yield from g['coordinates']

def points(k,m):
    if k=='rain':
        for r in load(k)['sites']:
            value=next((t for t in r['months'] if t['month']==f'2026-{m:02}'),None)
            if value:
                yield r['lon'],r['lat'],dict(id=r['id'],name=r['name'],period=value['month'],monthly_mm=value['total_mm'],rain_days=value['rain_days_ge1'])
    elif k=='auto':
        for a in load(k):
            yield a['x'],a['y'],{key:v for key,v in a.items() if key not in ('x','y')}
    elif k=='stations':
        for s in load(k):
            yield s['x'],s['y'],dict(name=s['name'],id=s['id'],station_m=s['station_m'],period=s['period'],
                **{key:v[m-1] for key,v in s.items() if isinstance(v,list)})
    else:
        seen=set()
        for f in load(k)['features']:
            x,y=f['geometry']['coordinates'][:2]
            p=f['properties']
            if k=='climate':
                if (x,y) in seen:continue
                seen.add((x,y))
                p={key:v[m-1] if isinstance(v,list) else v for key,v in p.items()}
            yield x,y,p

def distance(x,y,c,d):
    h=math.sin(math.radians(y-d)/2)**2+math.cos(math.radians(y))*math.cos(math.radians(d))*math.sin(math.radians(x-c)/2)**2
    return 12742.0176*math.asin(math.sqrt(min(1,h)))

def render(query):
    q=json.loads(query)
    spec['sample']=dict(title='規則樣點',credit='GeoTeachAI 框內 12 × 9 等經緯度樣點，非等面積或實測。',source=['https://hch-stack.github.io/GeoTeachAI/spatial/explore.txt'])
    if __package__:from . import zones
    else:import zones
    zone=q.get('zone')
    if zone:
        spec['zone']=zones.source(zone)
        q['box']=json.loads((ROOT/'zones.json').read_bytes())[zone]
    boundary=0
    w,s,e,n=map(float,q['box'])
    m=int(q['month'])
    r=float(q['km'])
    mode=q['mode']
    base=q['base']
    layers=list(dict.fromkeys(q['layers']))
    ground=[k for k in ('soil','rock','cover') if k in layers]
    depth=int(q.get('depth',0))
    if depth not in (0,1,2):raise ValueError('土壤深度不符')
    if ground:
        layers=[k for k in layers if k not in ground]+['ground']
        spec['ground']=dict(title='同址自然地理樣點',credit='GeoTeachAI 依座標配對，樣點不能代表全區。',source=['https://hch-stack.github.io/GeoTeachAI/spatial/match31.json'])
    elif 'ground' in layers:raise ValueError('請選擇土壤、岩性或土地覆蓋')
    if 'rain' in layers and m not in (9,10,11):raise ValueError('這份逐日觀測僅有 2026 年 9 至 11 月')
    if not (-180<=w<=180 and -180<=e<=180 and -90<=s<n<=90 and
            1<=m<=12 and 0<r<=20100 and mode in ['all','ew','ns','near'] and
            base in ['relief','surface','none','detail'] and all(k in colors for k in layers)):
        raise ValueError('請檢查經緯度、月份及圖層')
    span=e-w if e>w else e-w+360
    if w==e or min(span,n-s)<.00001 or not layers and base=='none':
        raise ValueError('請指定有效範圍並至少選一層')
    cx=(w+span/2+180)%360-180
    cy=(s+n)/2
    W=900
    H=max(180,min(1200,round(W*(n-s)/span)))
    def X(x):return (x-w)%360*W/span
    def Y(y):return (n-y)*H/(n-s)
    grid=None if base=='none' else detail() if base=='detail' else load(base)
    if base=='detail':
        spec[base]=dict(title='按需高程 z'+str(grid['zoom']),credit='Mapzen Terrain Tiles · AWS Open Data，來源依分區而異，解析度不等於精度。各區原始圖資署名 '+TERRAIN_CREDIT,source=['https://github.com/tilezen/joerd/blob/master/docs/attribution.md']+grid['urls'],inputs=grid['inputs'])
    method=q.get('analysis','basic')
    channel='streams' if 'streams' in layers else 'rivers'
    if method not in ('basic','slope','river','overlay') or method in ('river','overlay') and channel not in layers or method in ('slope','overlay') and not grid:raise ValueError('請確認方法需要的圖層')
    if method in ('river','overlay') and r>(100 if channel=='streams' else 500):raise ValueError('河流半徑超出可計算範圍')
    if method!='basic' and not any(k in layers for k in ['quakes','volcano','stations','climate','auto','rain','ground','sample']):layers.append('sample')
    climate_month=f'{m} 月氣候 ｜' if {'stations','climate'}.intersection(layers) else ''
    lines=[f'西 {w:g}° → 東 {e:g}° ｜南 {s:g}° → 北 {n:g}° ｜{climate_month}經緯度示意，圖框依範圍縮放']
    svg=[]
    rows=[]
    if grid:
        valid_pixels=0
        dx,dy=W/180,H/100
        for j in range(100):
            path=[]
            for i in range(180):
                x=(w+span*(i+.5)/180+180)%360-180
                z=sample(grid,x,n-(n-s)*(j+.5)/100)
                valid_pixels+=z is not None
                c=None if z is None else palette[sum(z>=b for b in bins)]
                if path and path[-1][0]==c:path[-1][2]+=1
                else:path.append([c,i,1])
            for c,i,l in path:
                if c:svg.append(f'<rect x="{i*dx}" y="{j*dy:.2f}" width="{l*dx+.1}" height="{dy+.1:.2f}" fill="{c}"/>')
        if not valid_pixels:lines.append('這個範圍未取到地表資料，請改用全球底圖或調整範圍。')
        lines+=['地表高度（公尺）　白色缺值，負值含海底，零值可能為水面。底圖以 180 × 100 點取樣。']
        if base=='surface':lines+=['臺灣地表含建物與植被，約 250 公尺一格，金門、馬祖等地可能缺值。']
        elif base=='detail':lines.append('按需下載地形，像元在中心約 %.1f 公尺，原始資料精度因地而異。'%(40030228*math.cos(math.radians(cy))/(256*2**grid['zoom'])))
        else:lines+=['全球格距 0.25°，南北約 28 公里，無法辨識地方地形。']
    for k in layers:
        if k not in ['rivers','streams','plates','coasts']:continue
        paths_svg=[]
        visible=k!='streams' or (20<n and s<27 and any(w<=x+4 and w+span>=x-4 for x in (121,481,-239)))
        for line in (paths(k) if visible else []):
            last=None
            for x,y in line:
                if last:
                    a,b=last
                    if min(y,b)<=n and max(y,b)>=s:
                        end=a+(x-a+180)%360-180
                        lo,hi=sorted((a,end))
                        shift=360*math.ceil((w-hi)/360)
                        while lo+shift<=w+span:
                            x1,x2=[round((v+shift-w)*W/span,1) for v in (a,end)]
                            y1,y2=round(Y(b),1),round(Y(y),1)
                            if (x1,y1)!=(x2,y2):paths_svg.append(f'M{x1} {y1}L{x2} {y2}')
                            shift+=360
                last=(x,y)
        svg.append(f'<path d="{"".join(paths_svg)}" stroke="{colors[k]}" stroke-width="{0.62 if k=="streams" else 1.7}" fill="none"/>')
    if mode=='ew':svg.append(f'<path d="M450 0V{H}" stroke="#222" stroke-dasharray="7 4"/>')
    if mode=='ns':svg.append(f'<path d="M0 {H/2}H900" stroke="#222" stroke-dasharray="7 4"/>')
    if mode=='near':
        svg.append(f'<path d="M440 {H/2}h20M450 {H/2-10}v20" stroke="black" stroke-width="3"/>')
        lines.append(f'以框中心 {cx:g}°, {cy:g}° 為準，僅統計框內球面距離 ≤ {r:g} 公里的點。')
    for k in layers:
        if k not in ['quakes','volcano','stations','climate','auto','rain','ground','sample']:continue
        sub=[]
        pts=(((w+(i+.5)*span/12+180)%360-180,s+(j+.5)*(n-s)/9,dict(id=j*12+i+1)) for j in range(9) for i in range(12)) if k=='sample' else points(k,m)
        if k=='ground':
            def samples():
                for item in load('rock'):
                    p={f:item[f] for f in ('card','name')}
                    if 'soil' in ground:
                        p.update({f:item[f][depth] for f in ('clay','sand','phh2o','soc')})
                        p['depth_cm']=['0–5','5–15','15–30'][depth]
                    if 'rock' in ground:p.update({f:item[f] for f in ('lithology','young_ma','old_ma','unit','source_id','map_id','reference','url')})
                    if 'cover' in ground:p.update(cover=item['cover'],cover_code=item['cover_code'])
                    yield item['x'],item['y'],p
            pts=samples()
        for x,y,p in pts:
            p=dict(p)
            if not (s<=y<=n and X(x)<=W):continue
            km=distance(x,y,cx,cy)
            if mode=='near' and km>r:continue
            if zone:
                status=zones.classify(zone,x,y)
                if status=='boundary':boundary+=1
                if status!='inside':continue
            group={'ew':'西' if X(x)<450 else '東','ns':'南' if y<cy else '北'}.get(mode,'範圍內')
            if method in ('slope','overlay'):
                p['slope_deg'],p['aspect_deg']=gradient(grid,x,y)
            if method in ('river','overlay'):
                dist=river(paths,channel,x,y)
                p.update(river_km=round(dist,4) if dist!=None else None,in_buffer=dist<=r if dist!=None else None)
            sub.append(dict(layer=k,lon=x,lat=y,center_km=round(km,3),group=group,
                            grid_m=sample(grid,(x+180)%360-180,y) if grid else None,**p))
            if method in ('river','overlay'):
                ring={True:'#aa0751',False:'#283c82',None:'#858585'}[p['in_buffer']]
                svg.append(f'<circle cx="{X(x):.2f}" cy="{Y(y):.2f}" r="8" stroke="{ring}" stroke-width="3" fill="none"/>')
            if p.get('aspect_deg')!=None:
                svg.append(f'<path transform="translate({X(x):.2f} {Y(y):.2f}) rotate({p["aspect_deg"]})" d="M0 -6V-17M-4 -13L0 -18L4 -13" stroke="#182923" stroke-width="1.8" fill="none"/>')
            svg.append(f'<circle cx="{X(x):.2f}" cy="{Y(y):.2f}" r="5" fill="{colors[k]}" stroke="white"><title>{escape(str(p.get("name",p.get("id",""))))}</title></circle>')
        sub.sort(key=lambda row:row['center_km'])
        rows+=sub
        counts='　'.join(f'{g} {sum(row["group"]==g for row in sub)}' for g in {'ew':'西東','ns':'南北'}.get(mode,''))
        lines.append(f'{spec[k]["title"]}　{len(sub)} 筆　{counts}')
        if method in ('river','overlay'):
            valid=[p for p in sub if p['in_buffer']!=None]
            near=[p for p in valid if p['in_buffer']]
            lines.append(f'距河線 ≤ {r:g} 公里有 {len(near)} 筆，可算距離 {len(valid)} 筆。')
            if method=='overlay':
                for label,group in [('環域內',near),('環域外',[p for p in valid if not p['in_buffer']])]:
                    v=[p['slope_deg'] for p in group if p['slope_deg']!=None]
                    if v:lines.append(f'{label}平均坡度 {sum(v)/len(v):.3f}°（{len(v)} 個有效點）')
        if method=='slope':
            v=[p['slope_deg'] for p in sub if p['slope_deg']!=None]
            if v:lines.append(f'有效 {len(v)} 點，平均坡度 {sum(v)/len(v):.3f}°。')
        if grid and sub:
            z=[row['grid_m'] for row in sub if row['grid_m'] is not None]
            lines.append(f'其中 {len(z)} 筆有格網值'+(f'，最低 {min(z)}、最高 {max(z)} 公尺。' if z else '。'))
    if method in ('river','overlay'):
        lines.append('以全圖最近河線估算平面直距，'+('優先臺灣河網，限 100 公里' if channel=='streams' else '全球主要河段含湖心線，限 500 公里')+'。超限、緯度達 80° 或範圍外留空，不能當作環域外。')
    if method in ('slope','overlay'):lines.append('相鄰格高差估算坡度，坡向為下坡方向，正北 0° 順時針。平地無坡向。海底與水面未排除。')
    if 'rain' in layers:
        v=[r['monthly_mm'] for r in rows if r['layer']=='rain' and r['monthly_mm']!=None]
        lines.append(f'2026 年 {m} 月自動站雨量，完整 {len(v)} 站。雨日以每日 ≥1 mm 計，缺測或雨跡不補零。')
        if v:lines.append(f'完整站月雨量算術平均 {sum(v)/len(v):.2f} mm，非面積平均。')
    if 'auto' in layers:lines.append('自動站是單一時刻的觀測，不能推論長期氣候。')
    if 'stations' in layers:lines.append('氣象署 1991–2020，新竹 1992–2020。依期末站址標點。站高是站址海拔，格網為周圍地表，兩者差距不能直接當成誤差。')
    if 'climate' in layers:lines.append('NASA POWER 2001–2025 格網樣點，降水為每日平均，與臺灣測站月總量分開解讀。')
    lines.append('河線以外的線條僅供疊圖。零筆表示所選資料沒有符合紀錄。分區計筆數，分界歸東或北，不能推論密度或因果。')
    keys=([base] if grid else [])+layers+ground
    if ground:lines.append('限 20 個同址樣點。土壤為模型值，岩性為概略圖單元，年代非實地定年，土地覆蓋為 2021 年格點。')
    if zone:
        keys.append('zone')
        lines.insert(0,zone+f' ｜依教學界線裁切，邊界待核 {boundary} 筆未納入。數值為點位統計，非面積平均。')
        paths_zone=[]
        for ring in zones.rings(zone):
            xy=[]
            for lon,lat in ring:
                if e<w and lon<w-0.00002:lon+=360
                xy.append(f'{(lon-w)*W/span:.2f},{Y(lat):.2f}')
            paths_zone.append('M'+' '.join(xy)+'Z')
        d=''.join(paths_zone)
        svg=[f'<defs><clipPath id="region"><path clip-rule="evenodd" d="{d}"/></clipPath></defs><g clip-path="url(#region)">',*svg,f'</g><path d="{d}" fill="none" stroke="#1c4638" stroke-width="1.5"/>']
    stats=zones.stats(rows)
    for k,entry in stats.items():
        for field,unit in [('instant_c','單次氣溫 °C'),('氣溫_攝氏','常年氣溫 °C'),('temp_c','格網氣溫 °C')]:
            value=entry['fields'].get(field)
            if value:lines.append(f'{unit} ｜{value["n"]} 點算術平均 {value["mean"]:.2f}')

    legend=[(colors[k],spec[k]['title']+' '+spec[k].get('period','')) for k in keys if k in colors]
    if method in ('river','overlay'):
        legend.extend([('#aa0751','紅圈 · 河流環域內'),('#283c82','藍圈 · 環域外'),('#858585','灰圈 · 無法判定')])
    if method in ('slope','overlay'):legend.append(('#182923','箭頭 · 下坡方向（示意）'))
    desc=[spec[k]['credit'] for k in keys]
    footer=[]
    if grid:
        for i,(color,label) in enumerate(zip(palette,['<0','0','1–99','100–499','500–999','1000–1999','2000–3499','≥3500 m'])):
            footer.append(f'<rect data-part="legend" x="{10+i*111}" y="{H+12}" width="14" height="14" fill="{color}"/><text data-part="legend" x="{30+i*111}" y="{H+25}">{escape(label)}</text>')
    for i,(color,label) in enumerate(legend):
        x,y=12+i%2*440,H+52+i//2*25
        footer.append(f'<circle data-part="legend" cx="{x}" cy="{y-6}" r="6" fill="{color}"/><text data-part="legend" x="{x+12}" y="{y}">{escape(label)}</text>')
    h=H+78+25*((len(legend)+1)//2)
    method={'ew':'東西分區','ns':'南北分區','all':'全框','near':f'框內距中心 ≤ {r:g} 公里'}[mode]
    if q.get('analysis') in ('river','overlay'):method+=f' · 河線環域 {r:g} km'
    if zone:method=method.replace('全框','區內')
    title='GeoTeachAI · '+method+' ｜'+(spec[base]['title'] if grid else '無高度底圖')
    for idx,content in enumerate([title,lines[0],*desc]):
        part = "title" if idx==0 else "place value" if idx==1 else "credit"
        while content:
            footer.append(f'<text data-part="{part}" x="8" y="{h}" font-size="13">{escape(content[:64])}</text>')
            content=content[64:]
            h+=19
    image=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" font-family="sans-serif" font-size="15"><rect width="900" height="{h}" fill="white"/><svg width="900" height="{H}" overflow="hidden">{"".join(svg)}</svg><rect width="900" height="{H}" stroke="#55665f" fill="none"/>{"".join(footer)}</svg>'
    return json.dumps(dict(svg=image,query=q,summary=lines,stats=stats,boundary=boundary,rows=rows,sources={k:spec[k] for k in keys}),ensure_ascii=False)
