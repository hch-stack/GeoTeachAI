"""Runs after chart.py and stat_plot.py in the browser. No user-supplied code."""
from bisect import bisect_right
from functools import lru_cache
import textwrap
TW_FIELDS={'net_moves':'淨遷移（人）','natural_change':'自然增減（人）','senior_pct':'65 歲以上人口占比（%）','dependency_ratio':'扶養比（每百名 15–64 歲人口）','age65':'65 歲以上人口（人）','age0_14':'0–14 歲人口（人）','age15_64':'15–64 歲人口（人）','population':'年底戶籍人口（人）','births':'出生登記（人）','deaths':'死亡登記（人）','move_in':'遷入登記（人）','move_out':'遷出登記（人）','density':'人口密度（人／平方公里）'}
@lru_cache(maxsize=2)
def projection49(encoded):
    shapes=json.loads(encoded)
    pts=[p for _,_,_,rings in shapes for r in rings for p in r]
    xs,ys=zip(*pts)
    scale=min(940/(max(xs)-min(xs)),465/(max(ys)-min(ys)))
    dx=500-(min(xs)+max(xs))*.5*scale
    dy=340-(min(ys)+max(ys))*.5*scale
    return shapes,scale,dx,dy
@lru_cache(maxsize=2)
def geometry(encoded):
    shapes,scale,dx,dy=projection49(encoded)
    return [(k,n,''.join('M'+' '.join('%.2f,%.2f'%(x*scale+dx,y*scale+dy) for x,y in r)+'Z' for r in rings)) for k,n,_,rings in shapes]
def international(c,packet,plot,geo):
    shapes=geometry(geo)
    col=packet['fields'].index(plot)
    keys={x[0] for x in shapes}
    vals={row[0]:float(row[col]) for row in packet['rows'] if row[col]!=None and row[0] in keys}
    assert len(vals)>=30 and all(math.isfinite(x) for x in vals.values())
    nums=sorted(vals.values())
    cuts=sorted(set(nums[len(nums)*i//5] for i in range(1,5))-{nums[0]})
    colors=['#e2f4ee','#9edccd','#53baae','#1c8387','#084b5e']
    basis='依數值分位分級'
    if nums[0]<0<nums[-1]:
        basis='以零為界，正負各分兩級'
        cuts=[nums[0]/2,0,nums[-1]/2]
        colors=['#ad421a','#feb887','#9edccd','#084b5e']
    # Classify with exactly the printed thresholds, including values on a break.
    cuts=sorted({float(f'{v:.5g}') for v in cuts if nums[0]<float(f'{v:.5g}')<=nums[-1]})
    s=[]
    for k,n,path in shapes:
        v=vals.get(k)
        fill='#dadfe0' if v is None else '#ffffff' if v==0 and nums[0]<0<nums[-1] else colors[bisect_right(cuts,v)]
        label=html.escape(k+' '+WORLD_TW.get(k,n)+' '+('未配對' if v is None else str(v)))
        s.append(f'<path d="{path}" stroke="#537674" stroke-width=".45" fill="{fill}" fill-rule="evenodd"><title>{label}</title></path>')
    def pretty(v):return f'{v:.5g}'
    for i in range(len(cuts)+1):
        label=('全部' if not cuts else '< '+pretty(cuts[0]) if i==0 else '≥ '+pretty(cuts[-1]) if i==len(cuts) else pretty(cuts[i-1])+'–<'+pretty(cuts[i]))
        if nums[0]<0<nums[-1] and i==bisect_right(cuts,0):
            label='0 < 值 < '+pretty(cuts[i]) if i<len(cuts) else '> 0'
        s.append(f'<rect data-part="legend" x="{20+i*173}" y="600" width="16" height="16" fill="{colors[i]}"/>'+text(40+i*173,614,label,min(13,220//max(1,len(label))),part='legend'))
    s.append(text(888,614,'灰色缺值',15,part='legend'))
    if nums[0]<0<nums[-1]:s.append(text(886,636,'白色為零',14,part='legend'))
    s.append(text(18,657,'Natural Earth 1:50m · Equal Earth · '+str(len(vals))+' 個經濟體配對 · '+basis,15))
    return ''.join(s),f'配對 {len(vals)} 個經濟體。只比較同一年，分界隨年份改變，灰色不等於零。'
def series(c,packet,plot):
    if c.get('render49'):
        return wdi_chart49(c,packet,plot,geo)
    group={'weatherplus':'weather','annual':'taiwan','ages':'taiwan','regions':'profiles','baseline':'climate'}.get(c['group'],c['group'])
    if group=='nature':x,y,caption=2,3,'沿線距離（公里）／高程（公尺）'
    elif group=='climate':x,y,caption=0,1,'月份／平均氣溫（°C）'
    else:x,y,caption=0,packet['fields'].index(plot),c['indicators'][plot]
    pairs=[(r[x],r[y]) for r in packet['rows']]
    xx=[a for a,b in pairs]
    yy=[b for a,b in pairs if b is not None]
    lo,hi=min(yy),max(yy)
    if lo==hi:lo,hi=lo-1,hi+1
    def px(v):return 128+816*(v-min(xx))/(max(xx)-min(xx))
    def py(v):return 560-392*(v-lo)/(hi-lo)
    s=text(122,133,caption,20,part='legend')
    for i in range(5):
        val=lo+(hi-lo)*i/4
        s+=f'<path d="M128 {py(val)}h816" stroke="#d8e4dc"/>'+text(117,py(val)+5,f'{val:.5g}',14,'end',part='value')
    if lo<0<hi:s+=f'<path d="M128 {py(0)}h816" stroke="#678796" stroke-dasharray="5 3"/>'
    last=None
    for i,(a,b) in enumerate(pairs):
        if i%max(1,math.ceil(len(xx)/10))==0 or i==len(xx)-1 and len(xx)<=16:s+=text(px(a),595,f'{a:g}',14,'middle',part='value')
        if b==None:
            last=None
            continue
        X,Y=px(a),py(b)
        if last:s+=f'<path d="M{last}L{X},{Y}" stroke="#176e60" stroke-width="2.6"/>'
        last=f'{X},{Y}'
        s+=f'<circle cx="{X}" cy="{Y}" r="3.2" fill="#155548"><title>{a} · {b}</title></circle>'
    return s+text(20,649,c['limit'][:62],14,part='place value'),'採原表數值，缺值不連線。'
def period_plot(c,packet,plot):
    compare=plot=='compare'
    rain=plot=='climate'
    rows=c['comparison']['rows'] if compare else packet['rows']
    assert [r[0] for r in rows]==list(range(1,13))
    if compare:
        assert all(r[1]==a[1] and r[3]==round(r[2]-r[1],2) for r,a in zip(rows,packet['rows']))
        lines=[(1,'1961–1990','#205e98'),(2,'1991–2020','#ad421a')]
    elif rain:
        lines=[(3,'平均日最高溫','#ac3b17'),(4,'平均日最低溫','#12587a')]
    else:
        lines=[(2,'月平均雨日（降水 ≥ 1 mm）','#205e98')]
    values=[num(r[j]) for j,_,_ in lines for r in rows]
    lo=math.floor(min(values)/5)*5 if compare or rain else 0
    hi=max(lo+5,math.ceil(max(values)/5)*5)
    if rain:
        assert all(num(r[1])>=0 and r[3]>=r[4] for r in rows)
        ceiling=max(50,math.ceil(max(r[1] for r in rows)/50)*50)
    def x(m):return 112+(m-1)*70
    def y(v):return 558-388*(v-lo)/(hi-lo)
    body=text(28,145,'°C' if compare or rain else '日',16)
    for i in range(6):
        yy=558-388*i/5
        body+=f'<path d="M77 {yy}h840" stroke="#d8e4dc"/>'+text(65,yy+5,fmt(lo+(hi-lo)*i/5),15,'end',part='value')
        if rain:body+=text(932,yy+5,fmt(ceiling*i/5),15,part='value')
    if rain:
        body+=text(930,145,'mm',16)+text(670,100,'▉ 月降水量（右軸）',17,fill='#397d80',part='legend')
    for r in rows:
        xx=x(r[0])
        body+=text(xx,588,str(r[0])+'月',15,'middle',part='value')
        if rain:
            h=388*r[1]/ceiling
            body+=f'<rect x="{xx-19}" y="{558-h}" width="38" height="{h}" fill="#98cecc"><title>{r[1]} mm</title></rect>'
    for i,(j,label,color) in enumerate(lines):
        body+=text(105+i*269,100,('● ' if i==0 else '■ ')+label,18,fill=color,part='legend')
        points=' '.join(f'{x(r[0])},{y(r[j])}' for r in rows)
        body+=f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>'
        for r in rows:
            xx,yy=x(r[0]),y(r[j])
            marker=f'<circle cx="{xx}" cy="{yy}" r="4"' if i==0 else f'<rect x="{xx-4}" y="{yy-4}" width="8" height="8"'
            body+=marker+f' fill="{color}"><title>{r[0]}月 {r[j]}</title>'+('</circle>' if i==0 else '</rect>')
    if compare:
        body+=text(10,623,'差值 °C',14,part='value')
        for r in rows:body+=text(x(r[0]),623,f'{r[3]:+.2f}',14,'middle',part='value')
        note='差值為後期減前期，兩期各月均至少 27 個有效年。單站差值無法判定變化成因。'
    else:
        note=('各月至少 27 個有效年。雙軸各自縮放，勿依交點判斷乾濕。日高低溫為平均值。' if rain else
              '雨日採每日降水至少 1 mm，含雪水當量。各月至少 27 個有效年，僅代表本站。')
    return body+text(20,664,note,14,part='value'),note

def core_chart(c,packet,plot,geo):
    assert plot in c['charts']
    if c.get('render49'):
        return wdi_chart49(c,packet,plot,geo)
    group={'weatherplus':'weather','annual':'taiwan','ages':'taiwan','regions':'profiles','baseline':'climate'}.get(c['group'],c['group'])
    footer={'weather':'NOAA NCEI · GHCN-Daily · '+c['period']+' 本站衍生統計','nature':'NOAA NCEI · ETOPO 2022，0.25° 格心','world':'World Bank WDI · CC BY 4.0','profiles':'World Bank WDI · CC BY 4.0','taiwan':'內政部戶政司 · 政府資料開放授權條款第 1 版','climate':'NOAA NCEI · GHCNm v4 QCF · 1991–2020 本站衍生月均溫'}[group]
    if group=='climate':footer=footer.replace('1991–2020',c['period'])
    title=c['title']
    if plot=='compare' or group=='weather':
        if plot=='compare':
            title=title.split('｜')[0]+' ｜ 同站月均溫比較'
            footer='NOAA NCEI · GHCNm v4 QCF · 本站衍生月均溫'
        else:title=title.split('｜')[0]+' ｜ '+c['period']+(' 氣候圖' if plot=='climate' else ' 雨日')
        body,note=period_plot(c,packet,plot)
    elif group=='world':
        title=plot+' ｜ '+title
        body,note=international(c,packet,plot,geo)
        if c['id']=='WB-EG.ELC.RNWX.ZS':
            body+=text(20,683,'原表有負值，水力與抽蓄口徑待釐清。不得視為負發電或用於排名。',15)
            note='原表有負值。'+note
    elif group=='taiwan':
        title=c['period']+' ｜ 臺灣鄉鎮市區 '+TW_FIELDS[plot]
        shapes=json.loads(geo)
        ids={g[0]:g[1] for g in shapes}
        assert len(packet)==368 and {r['code']:r['name'] for r in packet}==ids
        if 'county' in c:
            county=c['county']
            assert c['group'] in ('annual','ages') and county in {n[:3] for n in ids.values()}
            shapes=[s for s in shapes if s[1][:3]==county]
            packet=[r for r in packet if r['name'][:3]==county]
            title=title.replace('臺灣鄉鎮市區',county+'各鄉鎮市區')
        vals={r['name']:num(r[plot]) for r in packet}
        # cartography changes only the final drawing transform. Keep county
        # maps and the separate symbol renderer in their original positions.
        insets='county' not in c
        if plot in ('net_moves','natural_change'):
            body,_,note=cartography(shapes,vals,'signed',unit=' 人',insets=insets)
            body+=text(22,62,'登記總數之差，非比率。橙色為負，藍色為正，米白為零。',15,part='legend')
        elif plot=='senior_pct':
            vals={r['name']:100*r['age65']/r['population'] for r in packet}
            body,_,note=cartography(shapes,vals,'fixed',insets=insets)
            note+='按未取整比例分級，表列值四捨五入。'
            body+=text(22,62,'依原始人數計算後分級，顯示百分比已四捨五入。',15)
        elif plot=='dependency_ratio':body,_,note=cartography(shapes,vals,'quantile',unit=' 人',insets=insets)
        elif plot=='density':body,_,note=cartography(shapes,vals,'quantile',unit=' 人／平方公里',insets=insets)
        else:
            body,_,note,_=totals(shapes,vals,'symbol','人')
            if insets:note+='分級符號圖保留臺澎金馬的相對位置，部分遠離島圖形省略，行政區統計仍保留。'
    else:
        if group=='profiles':title=c['name']+' ｜ '+c['period']
        if group=='climate':title=c['title'].split('（1961')[0]+' ｜ '+c['period']+' ｜ '+str(c['lat'])+'°, '+str(c['lon'])+'°'
        body,note=series(c,packet,plot)
    header=''.join(text(22,30+j*23,v,17,part='title') for j,v in enumerate(textwrap.wrap(title,50 if group=="world" and c.get("english") else 88)))
    return json.dumps([svg(header+body+text(20,711,footer+' · '+c['id']+' · GeoTeachAI',14),730),note])

def symbols49(packet,year,geo):
    shapes,scale,dx,dy=projection49(geo)
    polygons=geometry(geo)
    centers={k:(x*scale+dx,y*scale+dy) for k,_,(x,y),_ in shapes}
    col=packet['fields'].index(year)
    data={r[0]:number49(r[col]) for r in packet['rows'] if r[col]!=None and r[0] in centers}
    assert len(data)>=30 and min(data.values())>=0
    positive=sorted(v for v in data.values() if v>0)
    cuts=sorted({positive[len(positive)*i//4] for i in range(1,4)}-{positive[0]})
    cuts=sorted({float(f'{v:.5g}') for v in cuts if positive[0]<float(f'{v:.5g}')<=positive[-1]})
    radius=[3,6,10,15]
    out=[]
    for k,n,path in polygons:
        fill='#edf6f4' if k in data else '#dadfe0'
        out.append(f'<path d="{path}" fill="{fill}" fill-rule="evenodd" stroke="#789090" stroke-width=".45"/>')
    for k,v in sorted(data.items(),key=lambda kv:-kv[1]):
        x,y=centers[k]
        size=radius[bisect_right(cuts,v)] if v else 2
        fill='#12587a' if v else '#ffffff'
        tip=html.escape(k+' '+str(v))
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size}" fill="{fill}" fill-opacity=".81" stroke="#153c42" stroke-width=".75"><title>{tip}</title></circle>')
    for i in range(len(cuts)+1):
        x=35+240*i
        label=('> 0' if not cuts else '0 < 值 < '+f'{cuts[0]:.5g}' if i==0 else
               '≥ '+f'{cuts[-1]:.5g}' if i==len(cuts) else f'{cuts[i-1]:.5g}–<{cuts[i]:.5g}')
        out.append(f'<circle data-part="legend" cx="{x}" cy="614" r="{radius[i]}" fill="#12587a"/>'+text(x+20,619,label,min(15,305//max(1,len(label))),part='legend'))
    out.append(text(980,649,'空心為零，灰色缺值',14,'end',part='legend'))
    note=f'配對 {len(data)} 個經濟體。正值依分位分級，界值近似。符號可能重疊，確切數字請查原表。'
    out.append(text(20,654,note,14))
    out.append(text(20,680,'Natural Earth 1:50m · Equal Earth · 符號表示總量級別，面積不與數值成正比。',14))
    return ''.join(out),note

def comparison49(packet,year,dots):
    col=packet['fields'].index(year)
    vals=sorted([(number49(r[col]),r[0]) for r in packet['rows'] if r[col]!=None],key=lambda p:(-p[0],p[1]))
    selected=vals if len(vals)<=10 else vals[:5]+vals[-5:]
    lo,hi=min(vals[-1][0],0),max(vals[0][0],0)
    pos=lambda v:245+590*(v-lo)/(hi-lo or 1)
    zero=pos(0)
    out=[f'<path stroke="#537674" d="M{zero} 100 V595"/>',text(zero,94,0,14,'middle',part='value')]
    for i,(v,k) in enumerate(selected):
        y=124+i*50
        x=pos(v)
        out.append(text(229,y+5,(WORLD_TW.get(k,'')[:10]+' '+k).strip(),15,'end',part='place'))
        if dots:
            out.append(f'<path d="M245 {y} H835" stroke="#dadfe0"/><circle cx="{x}" cy="{y}" r="7" fill="#12587a"/>')
        else:
            color='#ad421a' if v<0 else '#12587a'
            out.append(f'<rect x="{min(zero,x)}" y="{y-12}" width="{abs(zero-x)}" height="24" fill="{color}"/>')
        out.append(text(974,y+5,f'{v:,.7g}',16,'end',part='value'))
    note=f'共 {len(vals)} 個經濟體有值。'+('節錄最高與最低各五筆，同值按代碼排序。' if len(vals)>10 else '列出所有有值者。')+'僅比較當年數值，請核對量尺與定義。'
    out.append(text(20,647,note,16))
    return ''.join(out),note

def timeline49(packet,iso):
    row=next(r for r in packet['rows'] if r[0]==iso)
    pts=[(int(y),number49(v)) for y,v in zip(packet['fields'][1:],row[1:]) if v!=None]
    assert len(pts)>=3
    lo=min(v for _,v in pts)
    hi=max(v for _,v in pts)
    if math.isclose(lo,hi,rel_tol=1e-6):
        pad=max(abs(lo)*.05,1e-8) if lo else 1
        lo-=pad
        hi+=pad
    out=[]
    for i in range(5):
        y=560-i*110
        out.append(f'<path d="M156 {y} H965" stroke="#abc3be"/>'+text(144,y+5,f'{lo+(hi-lo)*i/4:,.7g}',15,'end',part='value'))
    prev=None
    for year,v in pts:
        x=164+793*(year-pts[0][0])/(pts[-1][0]-pts[0][0])
        y=560-440*(v-lo)/(hi-lo)
        if prev and year==prev[0]+1:
            out.append(f'<path d="M{prev[1]} {prev[2]} L{x} {y}" stroke="#12587a" stroke-width="2"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#12587a"><title>{year} · {v}</title></circle>')
        out.append(f'<g transform="translate({x} 585) rotate(-55)">'+text(0,0,year,14,'end',part='value')+'</g>')
        prev=year,x,y
    note=f'{len(pts)} 期有值。橫軸依實際年份排列，只連接相鄰年份。各地幣別或基期不同，請勿跨國比較絕對高低。'
    out.append(text(20,665,note,16))
    return ''.join(out),note

def wdi_chart49(c,packet,plot,geo):
    kind,key=plot.split('.',1)
    assert c['group']=='world' and kind==c['render49'] and packet['id']==c['id']
    title=c['indicators'][plot]+' ｜ '+c['title']
    if kind=='amount':
        body,note=symbols49(packet,key,geo)
    elif kind in ('relative','rain'):
        body,note=international(c,packet,key,geo)
        if kind=='rain':
            note='原表年份欄不代表當年實測，不能用來判讀年際變化。'
            body+=text(20,681,note,15)
    elif kind in ('score','signed'):
        body,note=comparison49(packet,key,kind=='score')
    else:
        assert kind in ('local','base')
        body,note=timeline49(packet,key)
    if c['id']=='WB-SH.MMR.RISK':
        body+=text(20,678,'「每幾人一人」的數字越大，風險越低。',16)
    heading=''.join(text(20,27+i*22,t,17,part='title') for i,t in enumerate(textwrap.wrap(title,53)))
    credit='World Bank WDI · CC BY 4.0 · '+c['id']+' · GeoTeachAI'
    return json.dumps([svg(heading+body+text(20,713,credit,14),730),note])

def number49(raw):
    # Some WDI economic aggregates in local currencies exceed the upload limit.
    value=float(raw)
    if not math.isfinite(value):
        raise ValueError('世界指標數值無效')
    return value
