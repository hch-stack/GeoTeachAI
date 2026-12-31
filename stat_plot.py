"""Reviewed data only. Uses chart.py in the same Python runtime."""
import random, zlib, array, sys, hashlib

def inside(x,y,ring):
    odd=False
    u,v=ring[-1]
    for a,b in ring:
        if (b>y)!=(v>y) and x<(u-a)*(y-b)/(v-b)+a:
            odd=not odd
        u,v=a,b
    return odd

def points(rings,count,rng):
    boxes=[]
    for ring in rings:
        xs,ys=zip(*ring)
        boxes.append((min(xs),min(ys),max(xs),max(ys)))
    weights=[(c-a)*(d-b) for a,b,c,d in boxes]
    # Rejection sampling over a mixture of boxes. Correct for overlapping boxes.
    for _ in range(count*150+500):
        if not count:return
        a,b,c,d=rng.choices(boxes,weights)[0]
        x,y=rng.uniform(a,c),rng.uniform(b,d)
        candidates=[i for i,(l,s,r,n) in enumerate(boxes) if l<=x<=r and s<=y<=n]
        if rng.randrange(len(candidates))==0 and sum(inside(x,y,rings[i]) for i in candidates)%2:
            yield x,y
            count-=1
    if count:raise ValueError('placement')

def totals(shapes,values,kind,unit):
    regions=[]
    for _,name,pt,rings in shapes:
        rings=[ring for ring in rings if all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in ring)]
        assert rings
        regions.append((name,pt,rings))
    xs,ys=zip(*(p for _,_,rings in regions for ring in rings for p in ring))
    scale=min(615/(max(xs)-min(xs)),540/(max(ys)-min(ys)))
    ox,oy=333-(min(xs)+max(xs))*scale/2,340-(min(ys)+max(ys))*scale/2
    def xy(p):return round(ox+p[0]*scale,2),round(oy+p[1]*scale,2)
    nums=sorted(v for v in values.values() if v>0)
    assert nums and min(values.values())>=0
    cuts=sorted({nums[len(nums)*i//4] for i in range(1,4)}-{nums[0]})
    weight=next(inc*10**i for i in range(-3,15) for inc in [1,2,5] if inc*10**i>=sum(nums)/1600)
    dot=kind=='dot'
    def size(i):return 2+2*i if len(values)>100 else 5+4*i
    body=text(676,105,'點子圖' if dot else '分級符號圖',23,part='legend')
    table=[]
    marks=[]
    if dot:
        body+=text(676,150,'每點約 '+fmt(weight)+' '+unit,19,part='legend')+text(676,188,'各區獨立四捨五入，可能為零點。',15,part='legend')
        body+=text(676,218,'區內隨機示意，非實際位置。',16,part='legend')
    else:
        for i in range(len(cuts)+1):
            label=('≥ '+fmt(cuts[i-1]) if i else '> 0')+(' 且 < '+fmt(cuts[i]) if i<len(cuts) else '')
            body+=f'<circle data-part="legend" cx="697" cy="{150+45*i}" r="{size(i)}" fill="#c75423"/>'+text(725,156+45*i,label+' '+unit,15,part='legend')
    body+=text(676,366,'灰色為缺資料，淡綠為有資料。',16,part='legend')+text(676,397,'零值不畫符號，符號可能重疊。',16,part='legend')
    for name,pt,rings in regions:
        value=values.get(name)
        path=''.join('M'+' '.join('%g,%g'%xy(p) for p in ring)+'Z' for ring in rings)
        label=html.escape(name+' '+('無資料' if value is None else fmt(value)+' '+unit))
        fill='#d7dddd' if value is None else '#e2f4ee'
        body+=f'<path d="{path}" stroke="#59817f" stroke-width=".6" fill="{fill}" fill-rule="evenodd"><title>{label}</title></path>'
        if value is None:continue
        row=[name,fmt(value)+' '+unit]
        if dot:
            count=math.floor(value/weight+.5)
            row.append(str(count)+' 點')
            positions=points(rings,count,random.Random(name))
            radius=1.6
        else:
            positions=[pt] if value else []
            radius=size(sum(value>=v for v in cuts))
        for p in positions:
            x,y=xy(p)
            marks.append((radius,f'<circle cx="{x}" cy="{y}" r="{radius}" fill="#c75423" fill-opacity=".78" stroke="white" stroke-width=".4"><title>{label}</title></circle>'))
        table.append(row)
    body+=''.join(m for _,m in sorted(marks,reverse=True))
    body+=text(26,666,'北 ↑　TWD97 / TM2 121 · 內政部地政司 2025-10-31 村里界簡化，省略部分遠離島圖形。',15)
    note='區內均勻抽樣，不能推論聚落或耕地位置。' if dot else '正值依排序分最多四組，圓的大小表示級別，非面積正比。'
    return body,730,note,table

def contour(config,grid):
    assert (grid['width'],grid['height'],grid['step'],grid['x0'],grid['y0'])==(1440,720,.25,-179.875,-89.875)
    data=array.array('h',zlib.decompress(base64.b64decode(grid['data'])))
    if sys.byteorder!='little':data.byteswap()
    assert len(data)==1440*720
    w,s,e,n=config['box']
    ratio=math.cos(math.radians((s+n)/2))
    scale=min(720/((e-w)*ratio),500/(n-s))
    def xy(x,y):return 65+(x-w)*scale*ratio,90+(n-y)*scale
    width,height=(e-w)*ratio*scale,(n-s)*scale
    body=f'<rect x="65" y="90" width="{width}" height="{height}" fill="#f0f6f5" stroke="#7e9895"/>'
    for x in (w,e):body+=text(xy(x,s)[0],620,str(x)+'°',15,'middle',part='value')
    for y in (s,n):body+=text(55,xy(w,y)[1],str(y)+'°',15,'end',part='value')
    levels=[-4000,-2000,-500,0,500,1000,2000,3000,4000,5000]
    colors=['#123963','#1a72ac','#4aaed4','#182e2e','#589b55','#a89c24','#d47d28','#af491e','#8c2743','#49133b']
    paths=[[] for _ in levels]
    for j in range((s+90)*4,(n+90)*4-1):
        for i in range((w+180)*4,(e+180)*4-1):
            cell=[(*xy(-179.875+a*.25,-89.875+b*.25),data[b*1440+a]) for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            if any(z==grid['nodata'] for x,y,z in cell):continue
            # Linear interpolation on two triangles; no extrapolation outside cell centers.
            for tri in (cell[:3],cell[2:]+cell[:1]):
                low,mid,high=sorted(tri,key=lambda p:p[2])
                for k,h in enumerate(levels):
                    if not low[2]<=h<high[2]:continue
                    def cross(a,b):
                        t=(h-a[2])/(b[2]-a[2])
                        return '%.2f,%.2f'%(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
                    paths[k].append('M'+cross(low,high)+'L'+(cross(low,mid) if h<mid[2] else cross(mid,high)))
    body+=text(814,97,'高程（公尺）',18,part='legend')
    table=[]
    for k,segments in enumerate(paths):
        if not segments:continue
        y=137+39*len(table)
        table.append([levels[k],'公尺'])
        body+='<path data-key-tail="true" fill="none" stroke="'+colors[k]+'" stroke-width="1.25" d="'+''.join(segments)+f'M816,{y}h36"/>'+text(864,y+6,levels[k],16,part='legend')
    assert table
    body+=text(24,663,'北 ↑　經緯度格網 · 負值為海平面以下，零線非精確海岸。僅供區域判讀，不可量距。',16)
    return body,730,'取樣間距 0.25°，格心間以三角形線性內插，僅列畫面內出現的等值線。',table

def overlay_paths(cfg,shapes,overlay):
    """Use the projected metres of the basemap, including cartography's reversed y axis."""
    layers=cfg['layers']
    world=cfg.get('geo')=='world'
    allowed={'rivers','latitude','cities'} if world else {'rivers','latitude','rail','streams','places','weather'}
    if (cfg.get('geo') not in ('world','county','town') or not shapes or cfg['kind']=='contour'
            or not isinstance(layers,list) or any(k not in allowed for k in layers)
            or len(set(layers))!=len(layers) or not overlay or overlay.get('epsg')!=(8857 if world else 3826)):
        raise ValueError('圖層與底圖不相容。')
    # Fail closed if a cached map pack or a changed station feed is paired with this renderer.
    for layer,digest in [('weather','0d0db179b0a55bb31f6773f64b46bf1e728a81df7e6d26fc557850cc3c1cb8d7'),
                         ('places','1ec1d180974863d2f6b827d0795aec31829e1ed3394a0f2567e0c0bf49b1bd4e'),
                         ('rail','42d7031dab2e54fe9d90eae75e05e1966bf16297fb34ee6cf8341bde0de2f9b0'),
                         ('streams','85a48d1999c6b2dd69cab6b29584435c55a8bfae926803ae5abec363ccd3005e')]:
        if layer in layers:
            snapshot=json.dumps(overlay.get(layer),ensure_ascii=False,separators=(',',':'),sort_keys=True)
            if hashlib.sha256(snapshot.encode()).hexdigest()!=digest:
                raise ValueError('參考圖層版本不符，請重新載入。')
    local=cfg.get('geo')=='town' and len(shapes)<368
    if local:
        areas=overlay.get('local',{})
        if not all(s[1] in areas for s in shapes):raise ValueError('缺少局部圖資。')
        overlay=dict(overlay)
        for layer in layers:
            parts=[item for s in shapes for item in areas[s[1]].get(layer,[])]
            if not parts:raise ValueError('這個範圍沒有可用的選錄圖層。')
            overlay[layer]={'local':parts} if layer=='streams' else parts
    rings=[r for _,_,_,parts in shapes for r in parts if world or
           all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in r)]
    xs,ys=zip(*(p for r in rings for p in r))
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    cx,cy,w,h=(500,338,930,505) if cfg['kind']=='shade' else (333,340,615,540)
    scale=min(w/(x1-x0),h/(y1-y0))
    dx=cx-(x0+x1)*scale/2
    dy=cy-(y0+y1)*scale/2
    def xy(x,y):return round(dx+scale*x,2),round(dy+scale*y,2)
    def lines(parts,ink,dash=''):
        path=''.join('M'+' '.join('%g,%g'%xy(x,y) for x,y in segment) for segment in parts)
        if not path:raise ValueError('所選範圍沒有對應圖層。')
        # A white casing keeps strokes legible over the darkest class in monochrome.
        return ''.join(f'<path d="{path}" fill="none" stroke="{c}" stroke-width="{width}"{dash}/>'
                       for c,width in [('white',2.4),(ink,1.15)])
    body='<g pointer-events="none">'
    labels=[]
    sources=[]
    if 'latitude' in layers:
        if world:
            parts=[]
            for degree,((left,y),(right,_)) in overlay['latitude'].items():
                if not y0<=y<=y1 or max(x0,left)>=min(x1,right):continue
                a,b=max(x0,left),min(x1,right)
                parts.append([(a,y),(b,y)])
                label='赤道' if degree=='0' else degree.lstrip('-')+'°'+('S' if degree.startswith('-') else 'N')
                x,py=xy(a,y)
                body+=f'<text data-part="legend" x="{x+1}" y="{py-5}" font-size="12" stroke="white" stroke-width="3" paint-order="stroke" fill="#361d48">{html.escape(label)}</text>'
        elif local:parts=overlay['latitude']
        else:
            parts=[[(x,y) for x,y in overlay['latitude'][0] if x0<=x<=x1]]
        body+=lines(parts,'#482763',' stroke-dasharray="8 5"')
        labels.append('虛線為選錄緯線' if world else '虛線為北緯 23.5°')
    if 'streams' in layers:
        extra=[seg for group in overlay['streams'].values() for seg in group]
        body+=lines(extra,'#015d7c',' stroke-dasharray="3 1.5"')
        labels.append('短虛線為補充選錄河段')
    if 'rivers' in layers:
        paths=overlay['rivers']
        if world:
            paths=paths[cfg['region']] if cfg.get('region') else [p for group in paths.values() for p in group]
        body+=lines(paths,'#1153a0')
        labels.append('白邊實線為選錄河段')
    if not world and ('rivers' in layers or 'streams' in layers):
        sources.append('經濟部水利署 RIVERLIN')
    body+='</g>'
    if 'rail' in layers:
        body+='<g id="tra-stations">'
        for code,name,x,y in overlay['rail']:
            a,b=xy(x,y)
            if not (x0<=x<=x1 and y0<=y<=y1):raise ValueError('車站超出圖幅，請確認全臺底圖。')
            body+=(f'<rect x="{a-1.5:.2f}" y="{b-1.5:.2f}" width="3" height="3" fill="#351334" stroke="white" stroke-width=".6">'
                   f'<title>臺鐵 {html.escape(code)} {html.escape(name)}</title></rect>')
        body+='</g>'
        labels.append('方點為臺鐵站（原表未列觀測日）')
        sources.append('國營臺灣鐵路股份有限公司 33425')
    if 'weather' in layers:
        body+='<g id="cwa-sites">'
        scale_marker=3.8 if local else 2.1
        for code,name,x,y in overlay['weather']:
            a,b=xy(x,y)
            if not (x0<=x<=x1 and y0<=y<=y1):raise ValueError('氣象站不在這張圖內。')
            r=scale_marker
            path=f'M{a},{b-r:.2f}l{r},{r*1.8:.2f}h{-2*r} Z'
            body+=(f'<path d="{path}" fill="#811e0e" stroke="white" stroke-width=".7">'
                   f'<title>氣象署 {html.escape(code)} {html.escape(name)}</title></path>')
        body+='</g>'
        labels.append('三角為氣象署測站')
        sources.append('中央氣象署 48901（2026 年 9–11 月）')
    if sources:sources.append('政府資料開放授權條款第 1 版')
    if 'places' in layers:
        body+='<g id="town-places">'
        for ident,name,town,x,y in overlay['places']:
            if not (x0<=x<=x1 and y0<=y<=y1):raise ValueError('城鎮超出圖幅，請確認全臺底圖。')
            a,b=xy(x,y)
            path=f'M{a},{b-5:.2f}l5,5 -5,5 -5,-5 Z'
            body+=f'<path d="{path}" fill="none" stroke="white" stroke-width="3.1"/>'
            body+=(f'<path d="{path}" fill="none" stroke="#4e1020" stroke-width="1.55">'
                   f'<title>城鎮 {html.escape(name)}（定位用）</title></path>')
        body+='</g>'
        labels.append('空心菱形為選錄城鎮')
        sources.append('Natural Earth 5.1.2 · 1:1,000 萬')
    if 'cities' in layers:
        cities=[item for item in overlay['cities'].values() if item[1] in {s[0] for s in shapes}]
        if not cities:raise ValueError('此區沒有選錄城市。')
        for name,_,a,b in cities:
            x,y=xy(a,b)
            body+=f'<circle cx="{x}" cy="{y}" r="3.6" fill="#391712" stroke="white" stroke-width="1.4"><title>{html.escape(name)}（定位用）</title></circle>'
        labels.append('圓點為選錄城市，非城市統計')
    if world and ('rivers' in layers or 'cities' in layers):sources.append('Natural Earth')
    return body,' · '.join(labels),' · '.join(sources)


def compose_layers(body,h,cfg,shapes,overlay):
    paths,legend,source=overlay_paths(cfg,shapes,overlay)
    # Lines stay behind the symbols, station squares stay visible over them.
    under,marker,over=paths.partition('<g id="tra-stations">')
    if not marker:under,marker,over=paths.partition('<g id="cwa-sites">')
    if not marker:under,marker,over=paths.partition('<g id="town-places">')
    i=body.find('<circle cx=')
    if i<0:i=len(body)
    body=body[:i]+under+body[i:]+marker+over+text(24,h-25,legend,14,part='legend')
    h+=26
    if source:
        body+=text(24,h-25,source,12 if len(source)>72 else 14)
        h+=26
    note=' · '.join(s for s in [legend,source] if s)+'。參考圖層供定位，不代表統計年份的變化或因果關係。'
    if 'weather' in cfg['layers']:note+='氣象署逐季降水量檔站址，測站可能重疊，非即時站況或觀測值。'
    if cfg.get('geo')=='town' and len(shapes)<368:
        if 'streams' in cfg['layers']:note+='局部圖選錄水利署具名河段，較全臺圖詳細，並非完整河網。'
        note+='僅顯示簡化行政界內的選錄地物，邊界附近可能有偏差。'
        return body,h,note
    if 'rail' in cfg['layers']:note+='臺鐵 T3903 共 246 個站點，非路線、月臺或出入口。'
    if 'streams' in cfg['layers']:note+='補充選錄 25 組名稱的簡化河段，非完整河網或流域。'
    if 'places' in cfg['layers']:note+='選錄本島 15 處城鎮，僅供定位，不代表市中心、都市範圍或人口規模。'
    return body,h,note

def stat_render(cfg,rows,shapes,credit,overlay=None):
    k,kind=cfg['id'],cfg['kind']
    title=cfg['title']
    if kind=='contour':
        body,h,note,table=contour(cfg,rows)
    elif cfg['geo']=='world':
        assert all(r[2]==cfg['year'] for r in rows)
        keys={s[0] for s in shapes}
        values={r[1]:num(r[3]) for r in rows if r[1] in keys}
        table=[[r[0],r[1],r[3]] for r in rows if r[1] in keys]
        assert len(values)==len(table)>=2
        title=(cfg['region'] or '全球')+' ｜ '+title.replace('世界各經濟體｜','')
        body,h,note=cartography(shapes,values,'quantile',world=True,unit=cfg['unit'])
        note+='依 Natural Earth 整國歸洲，僅顯示有對應界線的經濟體。'
    else:
        if cfg['county']:shapes=[g for g in shapes if g[1].startswith(cfg['county'])]
        if cfg['metric']=='density':
            values={row[0]:num(row[3]) for row in rows}
            assert len(values)==len(rows)==len(shapes)==368 and min(values.values())>0
        elif cfg['column']:
            ids={g[0]:g[1] for g in shapes}
            assert all(ids[r[1]]==r[0] for r in rows) and len(rows)==len(set(r[1] for r in rows))
            values={r[0]:num(r[cfg['column']]) for r in rows}
        else:
            opts=dict(year=cfg['year'],scale=cfg['geo'],county=cfg['county'])
            pop=population(k,rows,opts)
            values={name:dict(total=t,age65=a,rate=100*a/t)[cfg['metric']] for name,(t,a) in pop.items()}
        assert values.keys()<={g[1] for g in shapes}
        if cfg.get('focus'):
            shapes,values=focus_towns(cfg,shapes,values)
            title=cfg['focus']+' ｜ '+title.replace('臺灣 368 鄉鎮市區｜','').replace('臺灣鄉鎮市區','')
        if kind=='shade':
            body,h,note=cartography(shapes,values,'quantile',unit=cfg['unit'],insets=not cfg.get('layers'))
            table=[[name,fmt(v)+cfg['unit']] for name,v in values.items()]
        else:
            body,h,note,table=totals(shapes,values,kind,cfg['unit'])
        note+=cfg['limit']
    if cfg.get('layers'):
        body,h,layer_note=compose_layers(body,h,cfg,shapes,overlay)
        note+=layer_note
    result=svg(text(22,36,title,20,part='title')+body+text(22,h-16,credit+' · GeoTeachAI',14),h)
    return json.dumps([result,note,table])


def focus_towns(cfg,shapes,values):
    if cfg.get('geo')!='town':raise ValueError('只能選擇鄉鎮尺度。')
    name=cfg['focus']
    selected=[s for s in shapes if s[1]==name or s[1][:3]==name]
    filtered={s[1]:values[s[1]] for s in selected if s[1] in values}
    if not filtered:raise ValueError('此區未提供資料。')
    return selected,filtered

def teacher_map(entry,rows,shapes,overlay):
    cfg=entry['params']
    world=cfg['scale']=='world'
    keys={s[0] if world else s[1] for s in shapes}
    values={}
    unit=cfg['unit']
    for name,cell in rows[1:]:
        key=name.strip().upper() if world else name.strip().replace('台','臺')
        v=num(cell)
        if not cell.strip() or key not in keys or key in values or key.startswith('_'):raise ValueError()
        if cfg['mode']=='percent' and not 0<=v<=100:raise ValueError()
        if cfg['mode']=='amount' and v<0:raise ValueError()
        values[key]=v
    if len(values)<2 or not unit or len(unit)>12:raise ValueError()
    body,h,note=cartography(shapes,values,'quantile',cfg['mode']=='amount',world,unit,insets=not cfg['layers'])
    if cfg['layers']:
        body,h,extra=compose_layers(body,h,dict(cfg,geo=cfg['scale'],kind='shade'),shapes,overlay)
        note+=extra
    title=rows[0][1]+'（'+unit+'）'
    missing=len(keys-values.keys())
    if missing:
        message=f'缺資料 {missing} 區，不計為零。'
        note+=message+'彩色版以灰色表示，黑白版以斜線表示。'
        body+=text(971,670,message,15,'end',part='legend')
    if cfg['mode']=='amount':note+='圓面積表示總量，代表點不是實際位置。'
    body=text(24,37,title,20,part='title')+body+text(22,h-16,entry['credit']+' · GeoTeachAI',15)
    return json.dumps([svg(body,h),note,list(values.items())])
