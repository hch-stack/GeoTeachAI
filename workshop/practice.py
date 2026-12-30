"""A4 practice sheets, rendered in the same Pyodide runtime as the map exam."""
import html,math

def draw_practice(cfg,g,item,code,maps,number,total,form,mode):
    key=mode=='key'
    blank=mode=='blank'
    color=cfg['style']=='color'
    ink='#184332' if color else '#151515'
    accent='#a33716' if color else '#111'
    title=dict(monthly='氣候圖判讀',profile='等高線與地形剖面',zones='世界氣候帶',potential='氣候與典型植被推論')[g]
    version=('甲卷' if form=='A' else '乙卷') if cfg['pair'] else ''
    label=dict(key='教師解答',quiz='學生卷',blank='空白卷')[mode]
    buf=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="792" viewBox="0 0 1120 792" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif"><rect width="1120" height="792" fill="white"/>']
    put=buf.append
    def text(x,y,value,size=17,c=ink):
        put(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{html.escape(str(value))}</text>')
    def path(d,c='#777',w=1):
        put(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    text(40,38,'GeoTeachAI    /    填圖與判讀練習',16)
    text(40,82,f'{number+1} / {total}　{title}',27)
    text(861,42,version+'　'+label,20)
    if not key:text(799,81,'班級 ______    姓名 __________')
    path('M40 102H1080',ink,2)
    lon,lat=item['ll']
    if g=='monthly':
        temp,daily=maps[g][code]
        rain=[round(a*b,1) for a,b in zip(daily,[31,28,31,30,31,30,31,31,30,31,30,31])]
        high=math.ceil(max(rain)/50)*50 or 50
        low=min(-10,math.floor(min(temp)/10)*10)
        text(47,137,item['name']+f'　經度 {lon}°，緯度 {lat}°　｜　折線為月均溫，直條為估算月雨量')
        text(52,180,'°C');text(995,180,'mm')
        text(82,201,'mm',14);text(51,636,'°C',14)
        for j in range(6):
            y=210+76*j
            path(f'M100 {y}H990','#bbb')
            text(51,y+6,round(40-(40-low)*j/5))
            text(1002,y+6,round(high*(5-j)/5))
        line=[]
        for j,(t,r) in enumerate(zip(temp,rain)):
            x=138+74*j
            for y,value in [(616,str(j+1)+'月'),(201,r),(636,f'{t:g}')]:
                put(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="14" fill="{ink}">{value}</text>')
            if not blank:
                h=380*r/high
                put(f'<rect x="{x-21}" y="{590-h}" width="42" height="{h}" fill="{"#a0d4ec" if color else "#ccc"}" stroke="#555"/>')
                line.append(f'{x},{210+(40-t)*380/(40-low)}')
        if line:path('M'+' '.join(line),accent,3)
        text(47,664,'請依上方雨量與下方氣溫數值完成氣候圖，再判斷最暖月與最多雨月份是否重合。' if blank else '找出最暖月與降水量最多的月份，並描述兩者是否重合。')
        def months(seq):return '、'.join(str(i+1) for i,v in enumerate(seq) if v==max(seq))+'月'
        answer=f'最暖 {months(temp)}（{max(temp)}°C）　最多雨 {months(rain)}（{max(rain)} mm）'
        overlap=any(t==max(temp) and r==max(rain) for t,r in zip(temp,rain))
        answer+='　有月份重合' if overlap else '　月份不重合'
        if cfg['level']=='hard':
            text(47,688,'再算年溫差（最高月均溫減最低月均溫）。')
            answer+=f'　年溫差 {max(temp)-min(temp):.1f}°C'
        credit='NASA POWER 2001–2025 · CC BY 4.0 · 日均降水乘平年各月天數，圖上方標示雨量，下方標示氣溫。'
    elif g=='profile':
        seg=maps['sections'][code]
        z=seg['z']
        text(45,134,f'{lat}°N　由西向東，{lon}°E 至 {seg["end"]}°E　｜　等高距 500 公尺，粗線為 0 與整千公尺')
        put(f'<g transform="translate(107 158) scale({900/(len(z)-1)} 7.5)">')
        for h,d in seg['paths'].items():
            if d:path(d,ink if int(h)%1000==0 else '#777',.21 if int(h)%1000==0 else .11)
        # Let contours remain visible along the section line on monochrome copies.
        put(f'<path d="M0 15H{len(z)-1}" fill="none" stroke="{accent}" stroke-width=".25" stroke-dasharray="1 .6"/>')
        put('</g>')
        text(49,276,'西 A');text(1020,276,'B 東');text(45,174,'北 ↑')
        for i in range(5):
            y=623-i*52
            path(f'M107 {y}H1007','#bbb')
            text(48,y+5,str(i*1000),15)
        # Pair elevation controls with the same longitudinal grid on the profile.
        for j in range(7):
            i=round((len(z)-1)*j/6)
            x=107+900*i/(len(z)-1)
            path(f'M{x} 415V623','#aaa',.9)
            put(f'<circle cx="{x}" cy="270.5" r="3.5" fill="{ink}" stroke="white" stroke-width="1"/>')
            put(f'<text x="{x}" y="402" text-anchor="middle" font-size="15" fill="{ink}">{max(0,z[i])} m</text>')
        pts=[f'{107+900*i/(len(z)-1)},{623-max(0,v)*.052}' for i,v in enumerate(z)]
        if key:path('M'+' '.join(pts),accent,2.4)
        elif cfg['level']=='easy' and not blank:
            for p in pts[::12]:path('M'+p+'h1',ink,5)
        text(47,664,'沿 A–B 線估繪剖面，標出最高處。黑點高程對應下方直線，單位為公尺，海面以下以 0 表示。')
        answer=f'最高格點約 {max(z):,} 公尺，經度約 {lon+(seg["end"]-lon)*z.index(max(z))/(len(z)-1):.2f}°E。'
        if cfg['level']=='hard':
            a,b,c=[max(0,z[i]) for i in (0,(len(z)-1)//2,len(z)-1)]
            text(47,688,'比較 A 到中點及中點到 B 兩段的端點高差（取絕對值）。')
            answer+=f'　西段 {abs(b-a)} 公尺，東段 {abs(c-b)} 公尺。'
        credit='NOAA ETOPO 2022 · 臺灣 60 角秒地表網格，等高線由高程內插。垂直比例放大，非實測峰高。'
    else:
        easy=cfg['level']=='easy'
        zones=g=='zones'
        names=['熱帶','乾燥帶','溫帶','冷帶','極地'] if zones else ['熱帶雨林','熱帶莽原','沙漠疏生植被','半乾燥草原','硬葉林與灌叢','苔原']
        palette=['#1a6650','#f1c365','#96b54a','#9584bb','#4594ba','#cbdce8']
        if not color:
            # The same 7.6 px pattern period on both the scaled map and the legend.
            patterns=['M0 0H8V8H0Z','M0 8L8 0','M0 4H8','M0 0L8 8','M4 0V8','M0 4H8M4 0V8']
            put('<defs>')
            for prefix,scale in [('map',.35),('legend',.952)]:
                for j,d in enumerate(patterns):
                    put(f'<pattern id="{prefix}{j}" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="scale({scale})">')
                    put('<rect width="8" height="8" fill="#eee"/>')
                    path(d,ink,8 if not j else 1.45)
                    put('</pattern>')
            put('</defs>')
        def fill(j,prefix):
            return palette[j] if color else f'url(#{prefix}{j})'
        if zones:
            task='請自選一處標點，寫出當地的柯本氣候大類。' if blank else '依黑點位置與分布，寫出柯本氣候大類。'
        else:
            task='請在網紋或設色區內標一點，推論典型植被。' if blank else '推論黑點的典型植被。'
            task+='僅顯示六類氣候對照，白色未分類，不代表無植被。'
        text(46,134,task)
        put('<g transform="translate(70 152) scale(2.72)">')
        for k,d in maps[g].items():
            shade=fill(int(k)-1,'map')
            put(f'<path d="{d}" fill="{shade}"/>')
        put('</g>')
        if not blank:
            x,y=70+(180+lon)*2.72,152+(90-lat)*2.72
            put(f'<circle cx="{x}" cy="{y}" r="4.5" fill="black" stroke="white" stroke-width="2"/>')
            text(48,662,f'題點經度 {lon}°，緯度 {lat}°')
        if key or easy:
            for i,v in enumerate(names):
                x=48+169*i
                shade=fill(i,'legend')
                put(f'<rect x="{x}" y="680" width="20" height="16" fill="{shade}" stroke="{ink}"/>')
                text(x+26,694,v,15)
        answer=item['name']
        credit='Beck et al. (2023) · 1991–2020 Köppen-Geiger 1° · CC BY 4.0 · 重分類示意，植被為教學推論，非現況調查。'
    text(48,727,'參考解答　'+answer if key else '作答　_______________________________________________________________',18,accent)
    path('M40 742H1080')
    text(43,767,credit,14);text(925,767,'HgeoH / GeoTeachAI',14)
    return ''.join(buf)+'</svg>'
