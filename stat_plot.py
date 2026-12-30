"""Reviewed data only. Uses chart.py in the same Python runtime."""
import random, zlib, array, sys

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

def stat_render(cfg,rows,shapes,credit):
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
        if kind=='shade':
            body,h,note=cartography(shapes,values,'quantile',unit=cfg['unit'])
            table=[[name,fmt(v)+cfg['unit']] for name,v in values.items()]
        else:
            body,h,note,table=totals(shapes,values,kind,cfg['unit'])
        note+=cfg['limit']
    result=svg(text(22,36,title,20,part='title')+body+text(22,h-16,credit+' · GeoTeachAI',14),h)
    return json.dumps([result,note,table])
