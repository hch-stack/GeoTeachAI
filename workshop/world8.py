"""A4 map reading exercise. All coordinates in the same equirectangular map space."""
import csv,io,html
from decimal import Decimal,ROUND_HALF_UP
WDI={
'agriculture':('C75','可耕地占土地面積','2022','耕地比率不等於農業產量。還需要土壤、灌溉或作物資料。'),
'industry':('C16','製造業附加價值占 GDP','2022','占比不等於製造業規模。可再查產業結構或各國 GDP。'),
'trade':('C72','商品與服務貿易占 GDP','2018','進出口合計不等於貿易順差。可再查市場規模與進出口結構。'),
'population':('C100','都市人口年成長率','2024','成長率不等於都市化程度。可再查移入、自然增加與都市定義。'),
'transport':('C94','貨櫃港口運量','2015','國家合計包含轉運，無法推知單一港口運量。可另查航線及港口設施。')}
SETS={'A':[('USA','美國','new_york'),('AUS','澳洲','sydney'),('IND','印度','mumbai')],
      'B':[('CHN','中國','beijing'),('ARG','阿根廷','buenos_aires'),('CAN','加拿大','vancouver')]}

def draw_world(topic,world,relief,table,form,mode,style):
    card,title,year,limit=WDI[topic]
    if mode not in ('blank','quiz','key') or style not in ('bw','color'):raise ValueError('請核對製圖設定。')
    values={}
    for row in csv.DictReader(io.StringIO(table.lstrip('\ufeff'))):
        code=row['代碼']
        if row['資料卡']!=card or row['年份']!=year or code in values:raise ValueError('指標、年份或代碼錯誤。')
        if row['單位說明']!=('TEU' if topic=='transport' else '%'):raise ValueError('請核對單位。')
        values[code]=Decimal(row['數值'])
        if not values[code].is_finite():raise ValueError('無法讀取觀測值。')
    color=style=='color'
    quiz=mode!='blank'
    key=mode=='key'
    ink,accent,high,higher,river=('#203b34','#963921','#eddbac','#af814e','#116ca0') if color else ('#151515','#111','#dadada','#888','#222')
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="792" viewBox="0 0 1120 792" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif"><rect width="1120" height="792" fill="white"/>']
    def text(x,y,s,size=17,c=ink,bold=400):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{bold}">{html.escape(s)}</text>')
    text(36,37,'GeoTeachAI    /    跨圖層讀圖練習      ·      '+year+' 年',16)
    text(36,80,title+'與地理位置',28,ink,700)
    text(837,40,('甲' if form=='A' else '乙')+'卷　'+dict(blank='空白卷',quiz='學生卷',key='教師解答')[mode],20)
    if not key:text(815,78,'班級 ______   姓名 __________')
    out.append('<g transform="translate(36 111) scale(.74)">')
    for k,fill,line,width in [('land','#fafafa','none',0),('high',high,'none',0),('higher',higher,'none',0),('borders','none','#777',.85),('coast','none',ink,1),('rivers','none',river,1.6),('equator','none',ink,1.5)]:
        dash=' stroke-dasharray="9 5"' if k=='equator' else ''
        path=(relief if k in relief else world['paths'])[k]
        out.append(f'<path fill-rule="evenodd" d="{path}" fill="{fill}" stroke="{line}" stroke-width="{width}"{dash}/>')
    selected=[]
    scale=topic=='transport'
    for letter,(code,country,city) in zip('ABC',SETS[form]):
        name,x,y=world['points'][city]
        value=(values[code]/(10000 if scale else 1)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
        selected.append((value,letter,country,name,abs(250-y)))
        if quiz:
            out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{accent}" stroke="white" stroke-width="2"/>')
            out.append(f'<text x="{x+6}" y="{y-7}" font-size="24" font-weight="700" stroke="white" stroke-width="5" paint-order="stroke" fill="{accent}">{letter}</text>')
    out.append('</g>')
    text(36,504,'海拔 1,000 至未滿 2,500 公尺為淺色，2,500 公尺以上為深色。虛線為赤道，曲線含國界、海岸及選錄河段。',15)
    text(804,136,'國家統計  /  '+('萬 TEU（標準櫃）' if scale else '%'),19,accent,700)
    for i,(value,letter,country,name,_) in enumerate(selected):
        text(804,184+58*i,letter+'    '+(country if key else '______')+'    '+(f'{value:,.2f}' if quiz else '________'),19)
        if key:text(834,206+58*i,'參考城市 · '+name,14)
    text(804,363,'點位用城市協助定位。',16)
    text(804,392,'數值是所在國的整體統計，',16)
    text(804,419,'不能當作該城市的數值。',16)
    text(804,454,'候選：'+'、'.join(sorted(r[2] for r in selected)),15)
    text(36,546,'1    '+('在圖上自行標示三國，每國任選一城，再查原表填入數值。' if not quiz else '由海陸輪廓辨認 A、B、C 所在國家，填入右表。'),18)
    if not quiz:
        text(36,582,'2    畫出三地至赤道的垂線，按緯度高低排序。')
        text(36,621,'3    比較三國指標，列出還需哪些資料才能解釋差異。')
    else:
        nearest=min(selected,key=lambda r:r[4])
        maximum=max(selected)
        diff=maximum[0]-min(selected)[0]
        text(36,582,'2    哪個點距赤道最近？哪一國的指標最高？最高與最低相差多少？')
        text(36,615,'      '+(f'{nearest[1]}（{nearest[3]}）最近。最高為{maximum[2]}，依表列值相差 {diff:,.2f} '+('萬 TEU' if scale else '個百分點')+'。' if key else '__________________________________________________________________________________'),17,accent)
        text(36,656,'3    這三個城市的緯度足以解釋各國數值差異嗎？提出理由與一項需補查的資料。')
        text(36,692,'      '+('不足。城市與國家的尺度不同。'+limit if key else '__________________________________________________________________________________'),16,accent)
    provider=dict(agriculture='FAO',industry='各國統計及世界銀行',trade='各國統計及世界銀行',population='UN WUP',transport='UNCTAD')[topic]
    text(36,745,'World Bank WDI · '+provider+' · CC BY 4.0 · 節錄取至小數第二位。hch-stack.github.io/GeoTeachAI/samples/'+card+'.csv（完整署名）',14)
    text(36,769,'Natural Earth 5.1.2 · 等距圓柱投影，勿量面積。NOAA ETOPO 2022 · 15′ 取樣。城市為參考位置。',14)
    return ''.join(out)+'</svg>'
