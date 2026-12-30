"""Two synchronized maps, one A4 page. Pure Python in the teacher's browser."""
from html import escape

def draw_tw(data,form,mode,style):
    if form not in ('A','B') or mode not in ('quiz','key','blank') or style not in ('bw','color'):
        raise ValueError('請核對卷別、模式與色彩。')
    first=form=='A'
    key=mode=='key'
    blank=mode=='blank'
    color=style=='color'
    ink='#193d35' if color else '#161616'
    accent='#94432d' if color else '#111'
    tint='#e4f0eb' if color else '#eee'
    water='#006999' if color else '#111'
    bands=['#fff','#dbc58e','#955737'] if color else ['#fff','#bbb','#666']
    classes=['#fff','#b8dccc','#559787','#174343'] if color else ['#fff','#ccc','#888','#333']
    groups=data['counties']
    pair=[groups[c] for c in (('10007','10015') if first else ('10014','10009'))]
    river,rx,ry=data['points']['zhuoshui' if first else 'beinan']
    event=data['event']
    left,right=37,327
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="792" viewBox="0 0 1120 792" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif" stroke-linejoin="round" stroke-linecap="round">']
    put=out.append
    def text(x,y,value,size=16,bold=False,anchor='start',fill=ink):
        put(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{fill}">{escape(str(value))}</text>')
    def rect(x,y,w,h,fill,border='none'):
        put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{border}"/>')
    def path(d,stroke=ink,width=1,fill='none',attr=''):
        put(f'<path d="{d}" stroke="{stroke}" stroke-width="{width}" fill="{fill}" fill-rule="evenodd" {attr}/>')
    rect(0,0,1120,792,'white')
    text(34,34,'GeoTeachAI   /   臺灣地理探究',16,True)
    text(34,76,'山地、河川與人口分布',29,True)
    text(1084,36,('甲卷' if first else '乙卷')+'　'+{'key':'教師解答','quiz':'學生卷','blank':'空白練習'}[mode],20,True,'end')
    text(1084,75,'參考答案可接受合理的替代解釋' if key else '班級 __________　姓名 ______________',17,False,'end')
    path('M34 93H1085',ink,2)
    path('M605 110V696','#888')
    for origin,density in [(left,False),(right,True)]:
        text(origin,125,'圖二　2024 年底戶籍人口密度' if density else '圖一　高程、河段與震央',17,True)
        text(origin,161,'北 ↑',14)
        put(f'<g transform="translate({origin} 146) scale(.455)">')
        if not density:
            for i,k in enumerate(['high','higher'],1):
                path(data['relief'][k],'none',0,bands[i])
        for county in groups.values():
            shade=classes[sum(county['density']>=t for t in (100,500,1000))] if density and not blank else 'none'
            path(county['d'],ink,1.65,shade)
        if density and not blank:
            for county in groups.values():path(county['d'],'#aaa',.75)
        if not density:
            path(data['rivers'],'white',6)
            path(data['rivers'],water,3.4,attr='stroke-dasharray="10 4"')
        put('</g>')
        if not blank:
            for i,c in enumerate(pair):
                x,y=c['point']
                x=origin+.455*x
                y=146+.455*y
                u=origin+(-3 if x<origin+120 else 262)
                path(f'M{u} {y}H{x}','white',3)
                path(f'M{u} {y}H{x}',ink,1.25)
                put(f'<circle cx="{x}" cy="{y}" r="4" fill="{ink}" stroke="white" stroke-width="1.6"/>')
                rect(u-11,y-11,22,22,ink)
                text(u,y+6,'PQ'[i],16,True,'middle','white')
    def marker(x,y):
        put(f'<circle cx="{x}" cy="{y}" r="7" fill="white"/>')
        put(f'<circle cx="{x}" cy="{y}" r="4.3" stroke="white" stroke-width="2" fill="{accent}"/>')
        path(f'M{x-7} {y}h14M{x} {y-7}v14',accent,1.7)
    x,y=event['point']
    marker(left+.455*x,146+.455*y)
    if not blank:
        x,y=left+.455*rx,146+.455*ry
        u=left+(-3 if first else 262)
        path(f'M{u} {y+26}L{x} {y}','white',3)
        path(f'M{u} {y+26}L{x} {y}',ink,1.2)
        put(f'<circle cx="{x}" cy="{y}" r="4" fill="{water}" stroke="white" stroke-width="1.5"/>')
        rect(u-11,y+15,22,22,ink)
        text(u,y+32,'R',16,True,'middle','white')
    for i,label in enumerate(['未滿 1,000','1,000 至未滿 2,500','2,500 以上（公尺）']):
        row=624+22*i
        rect(left,row-12,20,14,bands[i],ink)
        text(left+28,row,label,14)
    path('M37 685h26',water,2,attr='stroke-dasharray="5 2"')
    text(71,690,'選錄河段',14)
    marker(161,685)
    text(175,690,'0403 震央',14)
    for i,label in enumerate(['未滿 100','100 至未滿 500','500 至未滿 1,000','1,000 以上（人／平方公里）']):
        row=624+22*i
        rect(right,row-12,20,14,classes[i],ink)
        text(right+28,row,label,14)
    text(630,125,'兩縣資料　｜　人口為 2024 年底戶籍人口',17,True)
    rect(628,140,455,32,tint)
    for x,t in [(638,'縣別'),(847,'人口（人）'),(1074,'面積（平方公里）')]:
        text(x,162,t,15,True,'start' if x==638 else 'end')
    for i,c in enumerate(pair):
        y=199+i*32
        text(638,y,c['name'],17,True)
        text(847,y,f"{c['population']:,}",17,False,'end')
        text(1074,y,f"{c['area']:,.4f}",17,False,'end')
    def section(y,title,question,answer):
        text(630,y,title,18,True)
        text(630,y+26,question,16)
        if key:
            for i,line in enumerate(answer):text(630,y+51+i*22,line,16,False,'start',accent)
        else:
            for dy in (53,78):path(f'M630 {y+dy}h450','#888')
    section(268,'1　位置與密度',
            '在圖二標出表中兩縣並設色，算出各縣密度至整數。' if blank else '辨認 P、Q，算出兩縣人口密度，四捨五入至整數。',
            [f"{'PQ'[i]}　{c['name']}　{c['density']:,} 人／平方公里" for i,c in enumerate(pair)])
    high=max(pair,key=lambda c:c['high']/c['cells'])
    section(379,'2　兩圖對照','哪一縣海拔 1,000 公尺以上占比較高？人口也較密嗎？',
            [f"{high['name']}高地占比較高，人口密度反而較低。","只比較兩縣，無法認定高程是造成差異的原因。"])
    section(490,'3　河川與聚落',
            '標出一條河川，還需何種資料判斷沿河人口分布？' if blank else 'R 在哪條河上？能從圖二判斷人口集中於河岸嗎？',
            [river+'。縣市平均值看不出縣內的分布。','可再疊合更細的人口網格與河岸範圍檢驗。'])
    section(601,'4　地震與災損','僅憑震央與圖二能找出災損最重的縣市嗎？為什麼？',
            ['不能。震央位置無法表示各地實際震度。','還需查當時的人口分布、建物耐震性與災損紀錄。'])
    path('M34 708H1085',ink)
    text(35,728,'本島 19 縣市示意，省略離島輪廓。密度以全縣市戶籍人口總數除以土地面積，非實際居住分布。圖一高程為 NOAA ETOPO 2022（60 角秒）。',13)
    text(35,749,'內政部戶政司 8410、地政司 2025-10-31 村里界合併簡化及水利署 RIVERLIN（政府資料開放授權條款第 1 版）。TWD97 TM2 121。',13)
    text(35,770,f"USGS 地震目錄 {event['id']}，臺灣時間 2024 年 4 月 3 日，矩震級 Mww {event['mag']}。單次事件不代表長期風險，圖上未標示斷層。",13)
    text(1084,770,'HgeoH / GeoTeachAI',13,True,'end')
    return ''.join(out)+'</svg>'
