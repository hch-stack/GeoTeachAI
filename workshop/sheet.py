"""Blank Map Workshop v1: pure Python, no network, student exports omit the key."""
import html,json,math,hashlib,re

def require(ok,message):
    if not ok:raise ValueError(message)

def deal(pool,count,seed,shuffle,limit=20):
    require(1<=count<=len(pool)<=limit and len(set(pool))==len(pool),'請確認題數和可用地點。')
    order=list(pool)
    if shuffle:
        order.sort(key=lambda k:hashlib.sha256((seed+':'+k).encode()).digest())
    # Opposite ends give the smallest possible overlap. Rotate for a full pool.
    a=order[:count]
    b=(order[count:]+order[:count])[:count]
    if count==len(pool):b=b[1:]+b[:1]
    return a,b

def symbols(kind,n,custom):
    presets={'abc':'ABCDEFGHIJKLMNOPQRST','han':'甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉',
             'num':[str(i+1) for i in range(20)],'circle':[chr(9312+i) for i in range(20)]}
    if kind=='custom':
        codes=[x.strip() for x in custom.split(',')]
        require(len(codes)==n and len(set(codes))==n and all(re.fullmatch(r'[A-Za-z0-9一-鿿①-⑳]{1,2}',x) for x in codes),'自訂代號須與題數相同，不能重複。每個限一至兩個中文字、英文字母或數字，以逗號分隔。')
        return codes
    return list(presets[kind][:n])

def sheet(data,q):
    topic=data.get('required')
    outline=data.get('outline')
    tw=data.get('base',q['region'])=='tw'
    require(not topic or topic in q['layers'],'缺少主題圖層。')
    X,Y=(523,167) if tw else (838,138)
    W,H=(792,1120) if tw else (1120,792)
    x0,y0,x1,y1=q['box']
    require(0<=x0<x1<=data['w'] and 0<=y0<y1<=data['h'] and x1-x0>=data['w']*.1 and y1-y0>=data['h']*.1,'框選範圍過小或超出圖面。')
    scale=min((X-84)/(x1-x0),(H-214)/(y1-y0))
    left=(X+16-scale*(x1-x0))/2
    top=(H+58-scale*(y1-y0))/2
    def pos(x,y):return left+(x-x0)*scale,top+(y-y0)*scale
    pts=data['points']
    pool=q['pool']
    require(all(k in pts and x0<=pts[k][1]<=x1 and y0<=pts[k][2]<=y1 for k in pool),'請重新選擇範圍內的地點。')
    require(q['layers'] and set(q['layers'])<=set(data['layers']),'請至少選一個支援的圖層。')
    if outline:require(q['n']<=12,'輪廓圖每張最多 12 題。')
    a,b=deal(pool,q['n'],q['seed'],q['draw']=='random',limit=len(pts) if outline else 20)
    require(not q['pair'] or len(pool)>1,'甲乙卷至少需要兩個候選地點。')
    version=q['form']
    chosen=b if version=='B' else a
    mode=q['mode']
    plain=q.get('plain',False) and mode=='blank'
    quiz=mode!='blank'
    key=mode=='key'
    codes=symbols(q['labels'],len(chosen),q['custom'])
    side=not plain and (q['layout']=='side' or key)
    inline=q['layout']=='inline'
    color=q['style']=='color'
    ink,edge,accent,fog,sea,riv=('#173831','#53675d','#006c58','#e1f0e7','#edf5ed','#2075ae') if color else ('#111','#555','#111','#eee','white','#222')
    def text(x,y,s,size=16,bold=400,anchor='start',c=None):
        return f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-size="{size}" font-weight="{bold}" fill="{c or ink}">{html.escape(str(s))}</text>'
    def path(d,c,width,fill='none',dash='none'):
        return f'<path d="{d}" stroke="{c}" stroke-width="{width}" fill="{fill}" fill-rule="evenodd" stroke-dasharray="{dash}"/>'
    def rect(x,y,w,h,c):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
    def dot(x,y,r,c):return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}"/>'
    label={'blank':'空白卷','quiz':'填代號卷','key':'教師解答卷'}[mode]
    prefix=('甲卷' if version=='A' else '乙卷')+'  /  ' if q['pair'] else ''
    prefix=data.get('examForm',prefix)
    title=data['title']+('' if topic else '縣市定位' if tw else '主要城市定位')+('（局部）' if q['crop'] else '')
    if plain:title=data['title']+('（局部）' if q['crop'] else '')
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif" stroke-linejoin="round" stroke-linecap="round">',
         rect(0,0,W,H,'white'),text(36,38,'GeoTeachAI    /    地理教學 AI     ·     填圖練習',15,700,c=accent),
         text(W-36,41,prefix+label,19,700,'end',accent),text(W-36,84,'教師用  ·  請分開列印' if key else '班級 ______   姓名 __________',16,400,'end'),
         rect(36,105,W-72,2,ink)]
    if plain:out=[out[0],out[1]]
    if q['title']:out.append('<g id="map-title">'+text(36,83,title,27,700)+'</g>')
    dx,dy=pos(0,0)
    out.append(f'<defs><pattern id="mesh" width="6" height="6" patternUnits="userSpaceOnUse">{dot(2,2,1,ink)}</pattern></defs>')
    out.append(f'<svg x="{left}" y="{top}" width="{scale*(x1-x0)}" height="{scale*(y1-y0)}" overflow="hidden"><g transform="scale({scale}) translate({-x0} {-y0})">')
    layers={'grid':('經緯線 10°',edge,.65,'2 4'),'borders':('縣市界' if tw else '國界',edge,1.12,'none' if tw else '4 2'),
            'coast':('海岸線',ink,1.85,'none'),'rivers':('主要河段',riv,1.4,'none'),
            'tropic':('北回歸線 ≈ 23.5°N',accent,1.6,'10 5'),'equator':('赤道 0°',accent,1.6,'10 5')}
    if outline:
        layers['borders']=('鄉鎮市區界線' if outline=='town' else '國家與地區界線',ink,1.2 if outline=='town' else .95,'none')
        if color:out.append(path(data['paths']['borders'],'none',0,sea))
    if color and 'coast' in q['layers']:out.append(path(data['paths']['land'],'none',0,sea))
    if topic in ('plates','flow','rivers'):
        layers['coast']=('海岸線',edge,1.1,'none')
    if topic=='plates':layers['plates']=('板塊界線','#a64326' if color else '#111',2.2,'7 3')
    if topic=='rivers':layers['rivers']=('選錄河段',riv,2,'none')
    if topic=='water':layers['water']=('河段、湖岸與運河',riv,2,'none')
    if 'drift' in q['layers']:layers['drift']=('局部流線','#6798ac' if color else '#888',1,'none')
    bands=[('high','1,000 至未滿 2,500 m','#ead7a6' if color else '#ccc'),('higher','2,500 m 以上','#bd8157' if color else '#888')]
    if topic=='relief':
        for k,_,shade in bands:out.append(path(data['paths'][k],'none',0,shade))
    for k,(_,c,sw,dash) in layers.items():
        if k in q['layers']:
            ds='none' if dash=='none' else ' '.join(str(float(z)/scale) for z in dash.split())
            line=path(data['paths'][k],c,sw/scale,dash=ds)
            out.append('<g class="graticule">'+line+'</g>' if k=='grid' else line)
    arrows=[]
    if topic=='flow':
        for k,o in data['flow'].items():
            x,y=pts[k][1:]
            if not (x0<=x<=x1 and y0<=y<=y1):continue
            # Compass bearing of the local velocity, equal length regardless of speed.
            bearing=math.degrees(math.atan2(o['u'],o['v']))
            arrows.append(pos(x,y))
            out.append(f'<g transform="translate({x} {y}) scale({1/scale}) rotate({bearing})">'+
                       path('M0 12V-12M-6 -4L0 -12L6 -4','white',5)+
                       path('M0 12V-12M-6 -4L0 -12L6 -4',riv,2.8)+'</g>')
    out.append('</g></svg>')
    if 'grid' in q['layers'] and data.get('bounds') and not tw:
        w,s,e,n=data['bounds']
        out.append('<g class="graticule" stroke="white" stroke-width="3" paint-order="stroke">')
        for lon in range(-180,180,10):
            px=(lon-w)*data['w']/(e-w)
            if w<lon<e and x0<=px<=x1:
                x,y=pos(px,y1)
                # Alternate margins on dense grids.
                if 10*data['w']*scale/(e-w)<38 and lon%20:
                    y=pos(px,y0)[1]-22
                out.append(text(x,y+16,str(abs(lon))+'°'+('W' if lon<0 else 'E' if lon else ''),12,500,'middle'))
        for lat in range(-90,90,10):
            py=(n-lat)*data['h']/(n-s)
            if s<lat<n and y0<=py<=y1:
                x,y=pos(x0,py)
                out.append(text(x-4,y+4,str(abs(lat))+'°'+('S' if lat<0 else 'N' if lat else ''),12,500,'end'))
        out.append('</g>')
    if outline!='world':out.append(text(42,129,'北 ↑',14,700))
    # Independent teaching annotations never replace authoritative point coordinates.
    for shape,x,y,x2,y2,val in q['notes']:
        require(all(math.isfinite(v) for v in [x,y,x2,y2]) and min(x,x2)>=32 and max(x,x2)<X-19 and min(y,y2)>110 and max(y,y2)<H-56,'標示超出地圖。')
        if shape=='text':
            require(1<=len(val)<=16 and x+len(val)*16<X-18,'文字過長，請縮短或向左移。')
            out.append(text(x,y,val,16,700))
        elif shape=='arrow':
            require(math.hypot(x2-x,y2-y)>8,'請拖曳箭頭。')
            angle=math.degrees(math.atan2(y2-y,x2-x))
            out.append(path(f'M{x},{y}L{x2},{y2}',ink,2.3)+f'<path transform="translate({x2},{y2}) rotate({angle})" d="M0 0l-14 -6v12Z" fill="{ink}"/>')
        else:
            require(shape in ['mesh','box'] and abs(x2-x)>8 and abs(y2-y)>8,'請拖曳出範圍。')
            out.append(path(f'M{x},{y}H{x2}V{y2}H{x}Z',ink,1.3,'url(#mesh)' if shape=='mesh' else 'white'))
    points=[pos(*pts[k][1:]) for k in chosen]
    placed=[]
    # Reserve a complete box for each code and optional writing line.
    width=72 if inline else 0
    for j,(x,y) in enumerate(points):
        def valid(u,v):
            if topic=='flow':
                # Keep the pointer across the arrow, never along its shaft.
                o=data['flow'][chosen[j]]
                dx,dy=u-x,v-y
                if abs(dx*o['u']-dy*o['v'])>.49*math.hypot(dx,dy)*math.hypot(o['u'],o['v']):return False
            return (49<=u<=X-36-width and 132<=v<=H-76
                    and all(math.hypot(max(u-a,0,a-u-width),v-b)>29 for a,b in arrows)
                    and all(abs(v-b)>31 or u>a+width+31 or a>u+width+31 for a,b in placed)
                    and all(i==j or abs(v-b)>22 or u>a+22 or a>u+width+22 for i,(a,b) in enumerate(points)))
        if str(j) in q['moves']:
            location=q['moves'][str(j)]
            require(valid(*location),'標籤重疊或超出範圍，請復原或另選位置。')
        else:
            tries=[(x,y)] if tw and not topic and not inline and chosen[j] not in ('10017','10018','10020','63000') else []
            for radius in ([42,54,68,90,114,150,182] if topic=='flow' else [34,48,64,83,109,138,168]):
                for i in range(16):
                    z=i*math.pi/8
                    tries.append((x+math.cos(z)*radius-(width if math.cos(z)<-.1 else 0),y+math.sin(z)*radius))
            location=next((point for point in tries if valid(*point)),None)
            require(location,'地點過於密集，請減少題數或改用旁側作答。')
        placed.append(location)
    if quiz:
        for (x,y),(u,v) in zip(points,placed):
            if outline:
                out.extend([path(f'M{x},{y}L{u},{v}','white',2.5),path(f'M{x},{y}L{u},{v}',ink,1.25)])
            elif math.hypot(u-x,v-y)>13:out.extend([path(f'M{x},{y}L{u},{v}','white',3.6),path(f'M{x},{y}L{u},{v}',ink,1.5),dot(x,y,5.3,'white'),dot(x,y,3.8,ink)])
        if outline:
            for x,y in points:out.extend([dot(x,y,2.6,'white'),dot(x,y,1.8,ink)])
        for (u,v),code in zip(placed,codes):
            out.extend([dot(u,v,15,'white'),dot(u,v,13.6,accent),text(u,v+5,code,13 if len(code)>1 else 16,700,'middle','white')])
            if inline:out.extend([rect(u+15,v-13,width-3,26,'white'),rect(u+18,v+10,width-10,1,ink)])
    out.append(rect(X-16,132,1,H-205,'#999'))
    header='解答對照' if key else '自由定位' if not quiz else '寫出地名' if side or inline else '讀圖練習'
    if topic and quiz and not key:header=data['task']
    if not plain:out.append(text(X,Y+15,header,20,700))
    note='請依代號核對答案。' if key else '請自行在圖上標出地點。' if not quiz else '依代號在下方填答。' if side else '請在圖上填答。' if inline else '請另紙作答。'
    if not plain:out.append(text(X,Y+47,data.get('instruction',note) if quiz else note,15))
    leg=[v for k,v in layers.items() if k in q['layers']] if q['legend'] else []
    if q['legend'] and topic=='relief':leg.extend((label,shade,11,'none') for _,label,shade in bands)
    if q['legend'] and topic=='flow':leg.append(('↑ 風向示意' if data.get('wind') else '↑ 局部平均流向',riv,2.8,'none'))
    ly=H-104-len(leg)*23
    if side:
        h=min(68,(ly-Y-94)/len(chosen))
        for i,k in enumerate(chosen):
            y=Y+75+h*i
            size=min(17,int(h*.7))
            out.extend([rect(X,y-14,27,min(24,h-2),fog),text(X+13,y+2 if h<23 else y+4,codes[i] if quiz else i+1,min(15,size),700,'middle',accent),rect(X+34,y+min(h*.34,11),W-X-73,.9,edge)])
            if key:out.append(text(X+40,y+2,pts[k][0],min(size,163//len(pts[k][0])),700))
            if quiz and k in data.get('cues',{}):
                out.append(text(X+36,y+27,data['cues'][k],13,400,c=edge))
    out.append('<g id="map-legend">')
    if leg:out.append(text(X,ly,'圖例',16,700))
    for j,(caption,c,sw,dash) in enumerate(leg):
        y=ly+22+j*23
        out.append(('<g class="graticule">' if caption.startswith('經緯線') else '<g>')+path(f'M{X},{y}h36',c,sw,dash=dash)+text(X+45,y+5,caption,14)+'</g>')
    out.append('</g>')
    if not plain:out.append(text(X,H-64,data['hint'] if topic else '代號指縣市範圍，非政府位置。' if tw else '邊界依底圖，河段經簡化。',13))
    credit='內政部地政司 · 2025-10-31 村里界合併簡化 · 本島 · 政府資料開放授權條款第 1 版 · TWD97 TM2 121' if tw else 'Natural Earth 1:50m · v5.1.2 · 公眾領域 · 等距圓柱投影 · 教學示意，不供量距'
    if outline:credit='示意輪廓供教學定位，黑點為區內代表位置，請勿用於量距或界址認定。'
    if topic:out.append(text(35,H-56,data['credit'],11))
    elif tw and 'rivers' in q['layers']:
        out.append(text(35,H-56,'經濟部水利署 RIVERLIN · 選錄 11 條河川同名河段，非完整河系 · 政府資料開放授權條款第 1 版',11))
    out.extend([rect(35,H-49,W-70,1,edge),text(35,H-22,credit,12),text(W-35,H-22,'HgeoH  /  GeoTeachAI',12,700,'end'),'</svg>'])
    return dict(svg=''.join(out),placed=placed,transform=[dx,dy,scale],overlap=len(set(a)&set(b)),order=chosen)

def render(payload):
    return json.dumps(sheet(region_data,json.loads(payload)),ensure_ascii=False)

def document(pages,large):
    """Standalone image-only PDF. No page URL, hidden answer layer or fonts needed."""
    items=[b'<< /Type /Catalog /Pages 2 0 R >>',b'']
    refs=[]
    for width,height,blob in pages:
        w,h=(841.89,1190.55) if large else (595.28,841.89)
        if width>height:w,h=h,w
        idx=len(items)+1
        refs.append(f'{idx} 0 R')
        items.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << /XObject << /I {idx+1} 0 R >> >> /Contents {idx+2} 0 R >>'.encode())
        items.append(f'<< /Type /XObject /Subtype /Image /Width {width} /Height {height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(blob)} >>\nstream\n'.encode()+blob+b'\nendstream')
        cmd=f'q {w} 0 0 {h} 0 0 cm /I Do Q'.encode()
        items.append(f'<< /Length {len(cmd)} >>\nstream\n'.encode()+cmd+b'\nendstream')
    items[1]=f'<< /Type /Pages /Count {len(refs)} /Kids [{" ".join(refs)}] >>'.encode()
    buf=bytearray(b'%PDF-1.4\n')
    offsets=[]
    for i,body in enumerate(items,1):
        offsets.append(len(buf))
        buf.extend(f'{i} 0 obj\n'.encode()+body+b'\nendobj\n')
    start=len(buf)
    buf.extend(f'xref\n0 {len(items)+1}\n0000000000 65535 f \n'.encode())
    for off in offsets:buf.extend(f'{off:010d} 00000 n \n'.encode())
    buf.extend(f'trailer\n<< /Size {len(items)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(buf)

def archive(files):
    import zipfile,io
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in files:z.writestr(name,data)
    return out.getvalue()
