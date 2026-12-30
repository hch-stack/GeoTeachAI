"""Selected World Bank economies. Only the latest common year in each stored table."""
import json, math, html, hashlib

def region_digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def region_frame(geo,keys):
    # Restrict the viewport to rings near each representative point. Render all rings
    # visible in that viewport, including adjacent countries and offshore islands.
    selected=[s for s in geo if s[0] in keys]
    if len(selected)<2:raise ValueError('至少需要兩個可配對的經濟體。')
    focus=len(keys)<=5
    coords=[]
    for code,_,point,rings in (selected if focus else geo):
        coords.append(point)
        for ring in rings:
            if not focus or any(abs(x-point[0])<750000 and abs(y-point[1])<750000 for x,y in ring):
                coords.extend(ring)
    xs,ys=zip(*coords)
    width=692 if focus else 942
    scale=min((width-58)/max(600000,max(xs)-min(xs)),438/max(400000,max(ys)-min(ys)))
    x0=(min(xs)+max(xs))/2
    y0=(min(ys)+max(ys))/2
    def xy(p):
        return round(26+width/2+(p[0]-x0)*scale,2),round(327+(p[1]-y0)*scale,2)
    return xy,width,focus

def region_refs(overlay,xy,width):
    if not overlay or overlay.get('epsg')!=8857:raise ValueError('請核對世界底圖投影。')
    def visible(p):
        x,y=xy(p)
        return 30<x<width+22 and 82<y<572
    rivers=[r for lines in overlay['rivers'].values() for r in lines if any(visible(p) for p in r)]
    lat=[]
    for deg,(a,b) in overlay['latitude'].items():
        left,y=xy(a)
        right,_=xy(b)
        if 100<y<570 and min(right,width+26)-max(left,26)>65:
            lat.append((deg,max(left,26),min(right,width+26),y))
    return dict(rivers=rivers,latitude=lat,cities=[c for c in overlay['cities'].values() if visible(c[2:])])

def region_kind(k,label):
    if k in ('C03','C34','C95','C69','C94','C96','C97','C98','D109','D110','D121','D122'):
        return 'proportional'
    if label.startswith(('淨移民人數','貨櫃港口運量','航空客運量','鐵路貨運周轉量')):
        return 'proportional'
    return 'shade'

def configurations():
    from pathlib import Path
    from studio_audit import IDS
    def read(path):return json.loads(Path(path+'.json').read_text())
    cards=read('api/cards')
    geo=read('geo/world')
    overlay=read('overlay-world')
    known={r[0] for r in geo}
    out={}
    for k in IDS:
        c=cards[k]
        if c['fields'][0] not in ('地區','經濟體'):continue
        rows=read('api/'+k)
        codes={r[1] for r in rows}
        if len(codes&known)<2:continue
        common=set.intersection(*[{int(r[2]) for r in rows if r[1]==code} for code in codes])
        year=str(max(common))
        xy,width,focused=region_frame(geo,codes)
        allowed=[a for a,items in region_refs(overlay,xy,width).items() if items]
        area='、'.join(r[0] for r in rows if r[2]==year) if focused else '全球有資料的經濟體'
        info='限選定經濟體，遠離主要區域的領土可能未顯示。' if focused else ''
        if codes-known:info+='未配對界線 '+ '、'.join(sorted(codes-known))+'，不補零。'
        for col in ([3,4] if k.startswith('RG') else [3]):
            unit=c['unit'].split('、')[col-3]
            metric=c['fields'][col].removesuffix('（'+unit+'）') if k.startswith('RG') else c['title'].split('｜')[-1]
            if k=='C03':metric='總人口'
            indicator=c['links'][col-3].split('/indicator/')[1]
            kind=region_kind(k,metric)
            out.setdefault(k,[]).append(dict(title=metric+' · '+year+' 年',year=year,area=area,unit=unit,kind=kind,
                    limit=info+c['limit'],layers=allowed,credit='World Bank WDI · '+indicator+' · CC BY 4.0 · '+k,
                    metric=metric,column=col,signature=region_digest(rows)))
    return out

def render(cfg,rows,geo,overlay):
    k,year,col=cfg['id'],cfg['year'],cfg['column']
    if cfg['signature']!=region_digest(rows) or col not in ([3,4] if k.startswith('RG') else [3]):
        raise ValueError('資料版本或欄位不符。')
    if cfg['kind']!=region_kind(k,cfg['metric']):raise ValueError('圖種與統計欄位不符。')
    selected=[r for r in rows if r[2]==year]
    codes={r[1] for r in rows}
    if {r[1] for r in selected}!=codes or len(selected)!=len(codes):raise ValueError('請核對共同年份與經濟體代碼。')
    points={c:p for c,_,p,_ in geo}
    data={r[1]:(r[0],float(r[col])) for r in selected if r[1] in points}
    if not all(math.isfinite(v) for _,v in data.values()):raise ValueError('統計值須為有限數。')
    xy,w,focus=region_frame(geo,codes)
    layers=cfg.get('layers',[])
    refs=region_refs(overlay,xy,w) if layers else {}
    if not isinstance(layers,list) or len(layers)!=len(set(layers)) or any(not refs.get(a) for a in layers):
        raise ValueError('此範圍不支援所選圖層。')
    body=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 744" width="1000" height="744" font-family="sans-serif"><rect width="1000" height="744" fill="white"/>']
    add=body.append
    def txt(x,y,s,size=16,part='',anchor='start',ink='#173a37'):
        add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" data-part="{part}" font-size="{size}" fill="{ink}">{html.escape(str(s))}</text>')
    def path(pts):
        return 'M'+' '.join('%g,%g'%xy(p) for p in pts)
    def fmt(v):
        return f'{v:,.4f}'.rstrip('0').rstrip('.') if abs(v)>=.001 else f'{v:.4g}'
    prop=cfg['kind']=='proportional'
    txt(26,36,cfg['title']+'（'+cfg['unit']+'）',23,'title')
    wide=focus and xy((1000000,0))[0]-xy((0,0))[0]<24
    subtitle='全球經濟體 · 有資料且底圖可配對者'
    if focus:subtitle='僅著色列出的經濟體，圖幅可能裁去離島或海外領土。'
    if wide:subtitle='太平洋島國分列圖幅兩側。請依代碼與右表比較，勿從圖上量距。'
    txt(26,65,subtitle,16)
    palette=['#e2f4ee','#9edccd','#53baae','#1c8387','#084b5e']
    levels=sorted(set(v for _,v in data.values()))
    if not prop and len(levels)>5:raise ValueError('小樣本分層設色最多五級。')
    def fill(v):
        return '#e8f2ee' if prop else palette[round(4*levels.index(v)/max(1,len(levels)-1))]
    add(f'<defs><clipPath id="regionClip"><rect x="26" y="78" width="{w}" height="498"/></clipPath></defs><g clip-path="url(#regionClip)">')
    for code,_,p,rings in geo:
        parts=[]
        for ring in rings:
            xs,ys=zip(*ring)
            left,top=xy((min(xs),min(ys)))
            right,bottom=xy((max(xs),max(ys)))
            if left>w+26 or right<26 or top>576 or bottom<78:continue
            parts.append(path(ring)+'Z')
        if not parts:continue
        color=fill(data[code][1]) if code in data else '#d7dddd'
        tip=html.escape(data[code][0]+' '+fmt(data[code][1])+' '+cfg['unit'] if code in data else '未列')
        add(f'<path d="{"".join(parts)}" stroke="#607a76" stroke-width=".65" fill-rule="evenodd" fill="{color}"><title>{tip}</title></path>')
    labels=[]
    if 'rivers' in layers:
        add('<path fill="none" stroke="#145aa0" stroke-width="1.3" d="'+''.join(path(r) for r in refs['rivers'])+'"/>')
        labels.append('實線為選錄河段')
    if 'latitude' in layers:
        for deg,x1,x2,y in refs['latitude']:
            add(f'<path d="M{x1},{y}H{x2}" stroke="#312153" stroke-width="1.2" stroke-dasharray="7 4"/>')
            txt(x1+2,y-3,'赤道' if deg=='0' else deg.lstrip('-')+'°'+('S' if deg.startswith('-') else 'N'),13,'legend')
        labels.append('虛線為緯線')
    if 'cities' in layers:
        for name,_,x,y in refs['cities']:
            a,b=xy((x,y))
            add(f'<circle cx="{a}" cy="{b}" r="3" fill="#212121" stroke="white"><title>{html.escape(name)}</title></circle>')
        labels.append('黑點為選錄城市')
    if prop:
        peak=max(map(abs,levels))
        if peak==0:raise ValueError('數值皆為零，無法比較符號。')
        for code,(name,v) in sorted(data.items(),key=lambda item:-abs(item[1][1])):
            if not v:continue
            x,y=xy(points[code])
            radius=round(23*math.sqrt(abs(v)/peak),5)
            color='#e87839' if v>0 else 'white'
            add(f'<circle cx="{x}" cy="{y}" r="{radius}" stroke="#482610" stroke-width=".85" fill="{color}" fill-opacity=".84"><title>{html.escape(name+" "+fmt(v))}</title></circle>')
            if v<0:add(f'<path d="M{x-radius*.72},{y}H{x+radius*.72}" stroke="#482610" stroke-width="1.6"/>')
    add('</g>')
    if focus:
        txt(735,104,'樣本原值（'+cfg['unit']+'）',15,'legend')
        used=[]
        for i,(code,(name,v)) in enumerate(data.items()):
            y=143+i*78
            x0,y0=xy(points[code])
            # A callout identifies the unit even when the polygon is smaller than a label.
            for dx,dy in [(31,-18),(-31,18),(31,18),(-31,-18),(0,34),(0,-34),(49,0),(-49,0)]:
                x1,y1=x0+dx,y0+dy
                if 48<x1<w+3 and 96<y1<561 and all(abs(x1-u)>39 or abs(y1-vv)>20 for u,vv in used):
                    break
            used.append((x1,y1))
            add(f'<g data-part="place"><path stroke="#151515" d="M{x0},{y0}L{x1},{y1}"/><rect x="{x1-18}" y="{y1-11}" width="36" height="21" fill="white" stroke="#151515"/>')
            txt(x1,y1+5,code,13,'place','middle')
            add('</g>')
            add(f'<rect data-part="legend" x="736" y="{y-14}" width="17" height="17" fill="{fill(v)}" stroke="#373737"/>')
            txt(762,y,code+' '+name,16,'place')
            txt(761,y+27,fmt(v),16,'value')
    if prop:
        marker='實心為正，空心橫線為負，零不畫圓。' if min(levels)<0 else '零不畫圓。'
        txt(25,615,'圓面積與絕對值成正比。'+marker,15,'legend')
        for j,ratio in enumerate((1,.25)):
            add(f'<circle data-part="legend" cx="{516+246*j}" cy="609" r="{23*math.sqrt(ratio)}" fill="#e87839"/>')
            txt(544+246*j,615,fmt(peak*ratio),14,'legend')
        labels.append('符號位置為區域代表點，可能重疊')
    else:
        txt(26,615,'各異值依大小分層，深色較高。選定經濟體僅供比較，無法代表整個區域。',16,'legend')
    txt(26,649,'灰色為未列或缺值，非零。'+'　'.join(labels),15,'legend')
    missing=sorted(codes-data.keys())
    info='配對 '+str(len(data))+'／'+str(len(codes))+' 個經濟體。'+('未配對 '+ '、'.join(missing)+'。' if missing else '')
    txt(26,684,info+'　Natural Earth · Equal Earth · 教學用簡化界線，勿據以量距。',15)
    txt(26,720,cfg['credit']+' · GeoTeachAI · 截取共同有值年。',15)
    table=[[r[0],r[1],year,r[col],cfg['unit']] for r in selected if r[1] in data]
    if wide:info+=subtitle
    if layers:info+='參考圖層為選錄地物，不代表統計年份的環境或因果關係。'
    return json.dumps([''.join(body)+'</svg>',info+cfg['limit'],table],ensure_ascii=False)
