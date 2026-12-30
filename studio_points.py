"""Position maps for reviewed CSV layouts. Pure Python in the browser.

Equal Earth with WGS84 authalic latitude matches the EPSG:8857 basemap.
The files already use SVG orientation (northing negated).
"""
import html
import hashlib
import json
import math

def project(lon,lat):
    lon,lat=float(lon),float(lat)
    if not (-180<=lon<=180 and -90<=lat<=90):
        raise ValueError('經緯度超出範圍。')
    e2=0.0066943799901413165
    e=math.sqrt(e2)
    def q(s):
        return (1-e2)*(s/(1-e2*s*s)+math.atanh(e*s)/e)
    qp=q(1)
    radius=6378137*math.sqrt(qp/2)
    m=math.sqrt(3)/2
    t=math.asin(m*q(math.sin(math.radians(lat)))/qp)
    a,b,c,d=1.340264,-0.081106,0.000893,0.003796
    x=radius*math.radians(lon)*math.cos(t)/(m*(a+3*b*t*t+7*c*t**6+9*d*t**8))
    y=radius*t*(a+b*t*t+c*t**6+d*t**8)
    return round(x),round(-y)

def signature(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def coordinates(key,rows):
    if not rows:raise ValueError('缺少經緯度資料。')
    if key.startswith('CL'):
        sites={}
        for name,x,y,month,*_ in rows:
            loc=(name,x,y)
            sites.setdefault(loc,set()).add(int(month))
        if any(m!=set(range(1,13)) for m in sites.values()) or len(sites)*12!=len(rows):
            raise ValueError('請先確認樣點月份與位置。')
        return 'point',[(name,[project(x,y)]) for name,x,y in sites],[[n,x+'°',y+'°'] for n,x,y in sites]
    if key.startswith('ZE'):
        path=[project(x,y) for _,_,x,y in rows]
        if any(float(b[0])<=float(a[0]) or abs(float(a[2])-float(b[2]))>180 for a,b in zip(rows,rows[1:])):
            raise ValueError('剖面座標次序不正確。')
        return 'route',[('取樣路線',path)],[[dist+' km',elev+' m',x+'°',y+'°'] for dist,elev,x,y in rows]
    if key.startswith('PH') and len(rows[0])==7:
        paths=[]
        table=[]
        for name,_,_,w,e,s,n in rows:
            if not (float(w)<float(e) and float(s)<float(n)):raise ValueError('經緯度外框無效。')
            # Constant-longitude edges curve on Equal Earth.
            ys=[float(s)+(float(n)-float(s))*j/64 for j in range(65)]
            edge=[project(w,y) for y in ys]+[project(e,y) for y in reversed(ys)]
            paths.append((name,edge+[edge[0]]))
            table.append([name,'經度 '+w+'° 至 '+e+'°','緯度 '+s+'° 至 '+n+'°'])
        return 'extent',paths,table
    if key.startswith('PH') or key=='EQ01':i=3
    elif key.startswith('HT') or key in ('T3903','V01','R24A'):i=1
    else:raise ValueError('尚未核對這份資料的欄位。')
    paths=[]
    table=[]
    for row in rows:
        name,x,y=row[0],row[i],row[i+1]
        paths.append((name,[project(x,y)]))
        record=[name,x+'°',y+'°']
        if key=='EQ01':record.extend([row[1],'深度 '+row[5]+' km','Mww '+row[6]])
        elif key=='T3903':record.append('站碼 '+row[3])
        elif len(row)>i+2:record.append('圖載高程 '+row[i+2]+' m')
        table.append(record)
    return 'point',paths,table

def frame(paths):
    xs,ys=zip(*(p for _,pts in paths for p in pts))
    x,y=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    scale=min(840/max(850000,max(xs)-min(xs)),430/max(480000,max(ys)-min(ys)))
    return x,y,scale

def reference(layout,overlay):
    if not overlay or overlay.get('epsg')!=8857:raise ValueError('圖層投影不符。')
    x,y,s=layout
    def within(p):return abs(p[0]-x)*s<464 and abs(p[1]-y)*s<242
    def crosses(line):
        # Require a segment visibly inside the crop. Exclude corner-only touches.
        for a,b in zip(line,line[1:]):
            if within(a) or within(b):return True
            if min(a[0],b[0])<x<max(a[0],b[0]) and within((x,a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]))):return True
        return False
    return dict(rivers=[line for group in overlay['rivers'].values() for line in group if crosses(line)],
                latitude=[(deg,line) for deg,line in overlay['latitude'].items() if crosses(line)],
                cities=[item for item in overlay['cities'].values() if within(item[2:])])

def configurations():
    from pathlib import Path
    def read(path):return json.loads(Path(path+'.json').read_text())
    overlay=read('overlay-world')
    out={}
    for key,r in sorted(read('api/cards').items()):
        if r.get('access')!='csv' or not any('經度' in field for field in r.get('fields',[])):continue
        rows=read('api/'+key)
        kind,paths,_=coordinates(key,rows)
        names=dict(point='定位圖',route='剖面取樣路線',extent='經緯度外框')
        allowed=[k for k,v in reference(frame(paths),overlay).items() if v]
        limit=r['limit']
        if kind=='extent':limit='僅示經緯度外框，非實際形狀、路徑或面積。'+limit
        if kind=='route':limit='此圖顯示剖面取樣路線，非海拔剖面曲線。'+limit
        if key=='T3903':limit+='世界底圖海岸高度簡化，站點可能看似落海，不作精確定位。'
        out[key]=[dict(title=r['title']+' · '+names[kind],year=r['period'],area='依樣本範圍',
                 unit=r['unit'],kind=kind,limit=limit,layers=allowed,
                 credit=read('api/'+key+'-links')[0]['credit'],signature=signature(rows))]
    return out

def render(cfg,rows,geo,overlay):
    key=cfg['id']
    if cfg.get('signature')!=signature(rows):raise ValueError('定位表與核對版本不符，請重新整理。')
    kind,paths,table=coordinates(key,rows)
    if kind!=cfg['kind']:raise ValueError('定位方式與資料欄位不相容。')
    layout=frame(paths)
    cx,cy,s=layout
    def xy(p):return round(500+(p[0]-cx)*s,2),round(331+(p[1]-cy)*s,2)
    def d(pts):return 'M'+' '.join('%g,%g'%xy(p) for p in pts)
    chosen=cfg.get('layers',[])
    if not isinstance(chosen,list) or len(chosen)!=len(set(chosen)):raise ValueError('圖層重複或格式錯誤。')
    refs=reference(layout,overlay) if chosen else {}
    if any(not refs.get(k) for k in chosen):raise ValueError('此圖幅內沒有指定的參考圖層，請查看該資料卡可用圖層。')
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 712" width="1000" height="712" font-family="sans-serif"><rect width="1000" height="712" fill="white"/>']
    add=out.append
    def text(x,y,string,part='',size=15,outline=False):
        edge=' stroke="white" stroke-width="3.5" paint-order="stroke"' if outline else ''
        add(f'<text x="{x}" y="{y}" data-part="{part}" fill="#193837" font-size="{size}"{edge}>{html.escape(str(string))}</text>')
    text(30,32,cfg['title'],'title',22)
    text(30,61,cfg['year'],'value',15)
    add('<defs><clipPath id="study"><rect x="28" y="81" width="944" height="500"/></clipPath></defs><g clip-path="url(#study)">')
    add('<rect x="28" y="81" width="944" height="500" fill="#f0f6fa"/>')
    for _,_,_,parts in geo:
        pieces=[]
        for ring in parts:
            xs,ys=zip(*ring)
            if (min(xs)-cx)*s>472 or (max(xs)-cx)*s< -472 or (min(ys)-cy)*s>250 or (max(ys)-cy)*s< -250:continue
            pieces.append(d(ring)+'Z')
        if pieces:add('<path d="'+''.join(pieces)+'" fill="#c1d6ca" stroke="#627e7c" stroke-width=".7" fill-rule="evenodd"/>')
    legend=[]
    if 'rivers' in chosen:
        add('<path fill="none" stroke="#2161a0" stroke-width="1.3" d="'+''.join(d(line) for line in refs['rivers'])+'"/>')
        legend.append('實線為選錄河段')
    if 'latitude' in chosen:
        for deg,line in refs['latitude']:
            add('<path fill="none" stroke="#59446b" stroke-width="1.2" stroke-dasharray="8 5" d="'+d(line)+'"/>')
            a,b=xy(line[0])
            label='赤道' if deg=='0' else deg.lstrip('-')+'°'+('S' if deg.startswith('-') else 'N')
            text(max(33,min(922,a)),max(95,b-3),label,'legend',13,True)
        legend.append('長虛線為緯線')
    labels=[]
    def tag(p,name):
        x,y=xy(p)
        w=len(name)*15+6
        for dy in (-11,24,-31,46,-53,68,-73,90):
            for dx in (7,-w-7):
                left=max(31,min(967-w,x+dx))
                baseline=y+dy
                if not 99<baseline<575:continue
                if any(abs(baseline-b)<18 and a<left+w and left<a+length for a,b,length in labels):continue
                labels.append((left,baseline,w))
                if abs(dy)>24:add(f'<path data-part="place" d="M{x},{y}L{left+w/2},{baseline-6}" fill="none" stroke="#373737"/>')
                text(left,baseline,name,'place',14,True)
                return
    if kind=='extent':
        for i,(name,pts) in enumerate(paths):
            edge=d(pts)
            add(f'<path d="{edge}" fill="none" stroke="white" stroke-width="3.7"/>')
            add(f'<path d="{edge}" fill="none" stroke="#953512" stroke-width="2.3" stroke-dasharray="4 2"><title>{html.escape(name)}</title></path>')
            tag(max(pts,key=lambda p:(-p[1],-p[0])),name)
        legend.insert(0,'短虛線框僅示經緯極值，非實際形狀、範圍或面積')
    elif kind=='route':
        pts=paths[0][1]
        add('<path d="'+d(pts)+'" fill="none" stroke="white" stroke-width="5"/>')
        add('<path d="'+d(pts)+'" fill="none" stroke="#993310" stroke-width="2.8" stroke-dasharray="10 3 2 3"/>')
        for i,p in enumerate((pts[0],pts[-1])):
            x,y=xy(p)
            fill='white' if i else '#191919'
            add(f'<circle cx="{x}" cy="{y}" r="5" fill="{fill}" stroke="#191919" stroke-width="2"/>')
            tag(p,['起點','終點'][i])
        legend.insert(0,'點畫線為剖面取樣路線，實心圓起、空心圓止')
    else:
        radius=2.5 if len(paths)>30 else 4.6
        for name,pts in paths:
            x,y=xy(pts[0])
            add(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="#9e260c" stroke="white" stroke-width="1.3"><title>{html.escape(name)}</title></circle>')
        if len(paths)<=7:
            for name,pts in paths:tag(pts[0],name)
        symbol='格網查詢點，非測站' if key.startswith('CL') else '震央，非受災範圍' if key=='EQ01' else '車站，非路線' if key=='T3903' else '圖載位置'
        legend.insert(0,'實心圓為'+symbol+'，密集處可能重疊')
    if 'cities' in chosen:
        for city,_,a,b in refs['cities']:
            x,y=xy((a,b))
            for ink,width in [('white',3.2),('#252525',1.6)]:
                add(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="none" stroke="{ink}" stroke-width="{width}"><title>{html.escape(city)}</title></rect>')
        legend.append('空心方框為選錄城市')
    add('</g><rect x="28" y="81" width="944" height="500" fill="none" stroke="#62817f"/>')
    text(28,612,'　·　'.join(legend),'legend',15)
    text(28,641,'Equal Earth 等積投影　·　Natural Earth 1:50m 概略底圖，海岸經簡化，近岸點可能看似落海。僅供定位，請勿量距。')
    text(28,668,cfg['credit']+'　·　GeoTeachAI 投影轉換與製圖')
    text(28,693,'原始資料與使用限制　hch-stack.github.io/GeoTeachAI/data/'+key+'.html',size=14)
    return json.dumps([''.join(out)+'</svg>',cfg['limit']+' '+'。'.join(legend)+'。經度東正西負，緯度北正南負。',table],ensure_ascii=False)
