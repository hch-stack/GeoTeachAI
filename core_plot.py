"""Runs after chart.py and stat_plot.py in the browser. No user-supplied code."""
from bisect import bisect_right
from functools import lru_cache
import textwrap
TW_FIELDS={'net_moves':'淨遷移（人）','natural_change':'自然增減（人）','senior_pct':'65 歲以上人口占比（%）','dependency_ratio':'扶養比（每百名 15–64 歲人口）','age65':'65 歲以上人口（人）','age0_14':'0–14 歲人口（人）','age15_64':'15–64 歲人口（人）','population':'年底戶籍人口（人）','births':'出生登記（人）','deaths':'死亡登記（人）','move_in':'遷入登記（人）','move_out':'遷出登記（人）','density':'人口密度（人／平方公里）'}
@lru_cache(maxsize=2)
def geometry(encoded):
    shapes=json.loads(encoded)
    pts=[p for _,_,_,rings in shapes for r in rings for p in r]
    xs,ys=zip(*pts)
    scale=min(940/(max(xs)-min(xs)),465/(max(ys)-min(ys)))
    dx=500-(min(xs)+max(xs))*.5*scale
    dy=340-(min(ys)+max(ys))*.5*scale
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
    s=[]
    for k,n,path in shapes:
        v=vals.get(k)
        fill='#dadfe0' if v is None else colors[bisect_right(cuts,v)]
        label=html.escape(k+' '+WORLD_TW.get(k,n)+' '+('未配對' if v is None else str(v)))
        s.append(f'<path d="{path}" stroke="#537674" stroke-width=".45" fill="{fill}" fill-rule="evenodd"><title>{label}</title></path>')
    def pretty(v):return f'{v:.5g}'
    for i in range(len(cuts)+1):
        label=('全部' if not cuts else '< '+pretty(cuts[0]) if i==0 else '≥ '+pretty(cuts[-1]) if i==len(cuts) else pretty(cuts[i-1])+'–<'+pretty(cuts[i]))
        s.append(f'<rect data-part="legend" x="{20+i*173}" y="600" width="16" height="16" fill="{colors[i]}"/>'+text(40+i*173,614,label,12,part='legend'))
    s.append(text(888,614,'灰色缺值',15,part='legend'))
    s.append(text(18,657,'Natural Earth 1:50m · Equal Earth · '+str(len(vals))+' 個經濟體配對 · 按當年數值分位，圖例已取近似值',15))
    return ''.join(s),f'配對 {len(vals)} 個經濟體。只比較同一年，分界隨年份改變，灰色不等於零。'
def series(c,packet,plot):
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
