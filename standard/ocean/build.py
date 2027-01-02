"""Pacific-centred overview and separate observed vectors. Run from repo root."""
from pathlib import Path
import csv,json,math
D=Path(__file__).parent
obs=json.loads(Path('workshop/observations.json').read_text())
land=json.loads(Path('workshop/world.json').read_text())['paths']['land']
noaa='https://oceanservice.noaa.gov/education/tutorial_currents/04currents3.html'
ref='https://www.britannica.com/science/ocean-current'
# Teaching paths in unwrapped longitude, latitude. Never infer a track from a point velocity.
flows=[
('黑潮','暖',[(123,21),(123,25),(130,30),(139,33),(148,36)]),
('北太平洋洋流','其他',[(151,38),(175,42),(205,44),(230,45)]),
('加利福尼亞涼流','寒',[(232,43),(233,36),(239,27),(245,22)]),
('北赤道洋流（太平洋）','其他',[(239,15),(210,14),(170,13),(131,14)]),
('東澳暖流','暖',[(151,-17),(156,-24),(156,-32),(153,-38)]),
('南太平洋洋流','其他',[(180,-45),(215,-43),(245,-42),(280,-42)]),
('秘魯涼流','寒',[(282,-39),(284,-24),(280,-13),(272,-6)]),
('南赤道洋流（太平洋）','其他',[(268,-6),(230,-7),(195,-10),(162,-13)]),
('墨西哥灣流','暖',[(281,26),(282,32),(287,36),(300,40)]),
('北大西洋洋流','暖',[(302,41),(315,45),(329,51),(345,59)]),
('加那利涼流','寒',[(346,35),(341,28),(339,21),(334,16)]),
('北赤道洋流（大西洋）','其他',[(331,14),(313,14),(300,16)]),
('巴西暖流','暖',[(324,-12),(322,-20),(314,-28),(309,-35)]),
('南大西洋洋流','其他',[(310,-40),(335,-41),(365,-40)]),
('本吉拉涼流','寒',[(374,-34),(371,-25),(368,-17),(364,-13)]),
('南赤道洋流（大西洋）','其他',[(361,-10),(345,-9),(329,-8)]),
('厄加勒斯暖流','暖',[(36,-27),(32,-32),(27,-36),(22,-38)]),
('南印度洋洋流','其他',[(32,-42),(57,-41),(85,-39),(105,-37)]),
('西澳涼流','寒',[(109,-35),(109,-28),(108,-20)]),
('南赤道洋流（印度洋）','其他',[(104,-15),(80,-14),(53,-16)]),
('南極繞極流','其他',[(36,-54),(98,-55),(160,-57),(218,-55),(277,-58),(295,-59),(320,-56),(370,-54)])]
def xy(x,y):return (50+4*(x-20),450-y*4)
def text(x,y,s,size=16,anchor='middle',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" {extra}>{s}</text>'
def draw(measured,mode,title):
    bw=mode!=''; blank=mode=='-blank'
    coast='#888' if bw else '#859e94'
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1540" height="1060" viewBox="0 0 1540 1060" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif" fill="#18211e"><rect width="1540" height="1060" fill="white"/><defs><path id="land" d="{land}"/><clipPath id="map"><rect x="50" y="90" width="1440" height="720"/></clipPath></defs>',
       text(50,54,('世界海陸分布' if blank else title),32,'start','id="map-title" font-weight="700"'),
       text(1490,52,'GeoTeachAI   /   全球氣候     •     等經緯度投影',19,'end'),
       '<g clip-path="url(#map)">',f'<rect x="50" y="90" width="1440" height="720" fill="{"white" if bw else "#f1f8fc"}"/>']
    for x in ([-738,702] if measured else [-750,690]):
        a.append(f'<use xlink:href="#land" transform="translate({x} 90) scale(1.44)" fill="{"#ececec" if bw else "#dae5dc"}" stroke="{coast}" stroke-width=".5"/>')
    a.append('</g><g class="graticule">')
    for i in range(30,361,30):
        x=xy(i,0)[0]+(12 if measured else 0)
        a+=[f'<path d="M{x} 90v720" stroke="#999" stroke-dasharray="3 7"/>',text(x,832,str(min(i,360-i))+'°'+('E' if i<180 else 'W' if 180<i<360 else ''))]
    for j in range(-60,61,30):
        y=xy(0,j)[1]
        a+=[f'<path d="M50 {y}h1440" stroke="#999" stroke-dasharray="{"3 7" if j else "10 3"}"/>',text(46,y+5,str(abs(j))+'°'+('N' if j>0 else 'S' if j else ''),15,'end')]
    a.append('</g><rect x="50" y="90" width="1440" height="720" fill="none" stroke="#888"/>')
    keys=[]
    data=[]
    if measured:
        for o in obs.values():
            x,y=xy((o['lon']-17)%360+17,o['lat']);x+=12
            r=14/math.hypot(o['u'],o['v'])
            data.append((o['name'],'其他',[(x-r*o['u'],y+r*o['v']),(x+r*o['u'],y-r*o['v'])]))
    else:data=[(s,k,[xy(*p) for p in pts]) for s,k,pts in flows]
    if not blank:
        for i,(name,k,pts) in enumerate(data):
            c='#111' if bw else {'寒':'#1260ad','暖':'#b33922','其他':'#18554f'}[k]
            d='M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
            a.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="4" stroke-dasharray="{"9 4" if k=="寒" else "none"}"/>')
            for n in ([1,3,5,7] if i==20 else [len(pts)-1]):
                x,y=pts[n];u,v=pts[n-1]
                a.append(f'<path transform="translate({x} {y}) rotate({math.degrees(math.atan2(y-v,x-u))})" d="M4 0L-13 -8L-10 0L-13 8Z" fill="{c}"/>')
            x,y=pts[0]
            dx,dy=((-18,-15) if measured else (0,-17))
            if not measured and i in [2,6,10,14,18]:dx,dy=19,0
            if not measured and i in [4,12]:dx,dy=-17,0
            if not measured and i in [0,8,16]:dx,dy=20,6
            if not measured and i==13:dx,dy=0,19
            if measured and i in [2,3,5]:dx,dy=21,-17
            if measured and i==8:dx,dy=-11,-24
            if measured and i==7:dx,dy=-17,19
            a.extend([f'<circle cx="{x+dx}" cy="{y+dy}" r="13" fill="{c}" stroke="white"/>',text(x+dx,y+dy+5,i+1,15,'middle','fill="white"')])
            if measured:a.append(f'<circle cx="{sum(p[0] for p in pts)/2}" cy="{sum(p[1] for p in pts)/2}" r="4" stroke="white" fill="{c}"/>')
            if mode!='-practice':
                suffix='（'+k+'）' if k!='其他' else ''
                cols=5 if measured else 7
                keys.append(text(48+(i%cols)*(290 if measured else 210),871+34*(i//cols),f'{i+1}  {name}{suffix}',16,'start',f'fill="{c}"'))
    msg='圓點為網格中心。等長箭頭只示流向，非流速或路徑。資料截至 2023-02-28，起年未列。' if measured else '示意位置，非航行路徑。暖流用實線、寒流用虛線，其餘實線只示流向。北印度洋隨季風改變，省略季節性流系。'
    if not blank:a.append(text(50,985,msg,18,'start'))
    a.append(text(50,1024,'底圖 Natural Earth 1:50m v5.1.2   /   '+('NOAA Global Drifter Program · annual means · CC BY 4.0' if measured else '環流概念參考 NOAA Ocean Service · Boundary Currents 及 Britannica · Ocean current'),17,'start'))
    return ''.join(a)+'<g id="map-legend">'+''.join(keys)+'</g></svg>'
items=[]
for m in [False,True]:
    key='drifters' if m else 'gyres'
    title='世界主要洋流｜十處年平均流向' if m else '世界表層洋流｜五大副熱帶環流'
    for mode in ['', '-bw','-practice','-blank']:
        svg=draw(m,mode,title)
        (D/(key+mode+'.svg')).write_text(svg)
        if m and mode=='-bw':Path('outlines/svg/currents.svg').write_text(svg)
    with (D/(key+'.csv')).open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n')
        if m:
            w.writerow(['id','name','longitude','latitude','east_m_s','north_m_s','url'])
            for i,o in enumerate(obs.values(),1):w.writerow([i]+[o[k] for k in ['name','lon','lat','u','v','url']])
        else:
            w.writerow(['id','name','class','schematic_only'])
            for i,(name,k,_) in enumerate(flows,1):w.writerow([i,name,k,True])
    items.append(dict(id=key,title=title,unit='全球洋流',category='實證地圖' if m else '概念示意圖',level='探究' if m else '必備',codes=['地Ba-Ⅴ-2'],source='NOAA Global Drifter Program · CC BY 4.0' if m else 'NOAA Ocean Service、Britannica｜概念整理',url='https://erddap.aoml.noaa.gov/gdp/erddap/info/drifter_annualmeans/index.html' if m else noaa, references=[] if m else [ref],limit='十處網格年平均向量，資料截至 2023-02-28，起年未列。CSV 含逐點原表網址。' if m else '選繪主要流系。CSV 僅為圖號對照，不能量測流速、實際路徑或季節變動。'))
(D/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2))
