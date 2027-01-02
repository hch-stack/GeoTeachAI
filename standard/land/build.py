"""Run python standard/land/build.py with NumPy and contourpy."""
from pathlib import Path
import json,csv,hashlib
import xml.etree.ElementTree as ET
import numpy as np
import contourpy

D=Path(__file__).resolve().parent
R=D.parents[1]
def load(name):return json.loads((R/name).read_bytes())
banks=load('workshop/banks.json')
items=[]
def path(d,fill='none',stroke='none',w=2,extra=''):
    add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-linejoin="round" stroke-width="{w}" {extra}/>')
def t(x,y,s,n=21,align='start',b=False,c=None,halo=False):
    edge='stroke="white" stroke-width="6" paint-order="stroke"' if halo else ''
    add(f'<text x="{x}" y="{y}" text-anchor="{align}" font-weight="{700 if b else 400}" font-size="{n}" fill="{c or ink}" {edge}>{s}</text>')
def draw(key,title,url,credit,limit,rows,plot,refs=(),geo=True):
    global add,full,blank,bw,ink,blue,red,sand,green
    unit='臺灣地形' if geo else '地形判讀'
    cat='實證地圖' if geo else '概念示意圖'
    codes=['地Ab-Ⅳ-2'] if geo else ['地Bb-Ⅴ-3'] if key=='contour-forms' else ['地Bb-Ⅴ-2','地Bb-Ⅴ-3']
    items.append(dict(id=key,unit=unit,title=title,category=cat,level='必備',codes=codes,source=credit,limit=limit,url=url,references=list(refs)))
    with (D/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)
    for mode in ('','-bw','-practice','-blank'):
        full=mode in ('','-bw')
        blank=mode=='-blank'
        bw=mode in ('-bw','-blank')
        ink,blue,red,sand,green=('#202020','#222222','#333333','#dddddd','#bcbcbc') if bw else ('#183342','#086595','#a23822','#f2d6a2','#8dcab0')
        svg=[]
        add=svg.append
        add('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif">')
        add(f'<title>{title}</title><rect width="1200" height="820" fill="white"/>')
        t(48,60,title,34,b=True)
        t(1150,58,unit+'　／　'+(cat if full else '空白版' if blank else '練習版'),21,'end')
        path('M48 87H1152 M48 712H1152',stroke=ink,w=1.5)
        plot()
        t(48,752,limit,19)
        t(48,791,'來源　'+credit,17)
        add('</svg>')
        data='\n'.join(svg)
        ET.fromstring(data)
        (D/(key+mode+'.svg')).write_text(data)
def X(x):return 600+146*(x-121)
def Y(y):return 405-159*(y-23.6)
def points(arr):return 'M'+' '.join(f'{x:.2f},{y:.2f}' for x,y in arr)
raw=(R/'spatial/tw.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==load('spatial/layers.json')['tw']['sha256']
g=json.loads(raw)
cg=contourpy.contour_generator(x=X(g['x0']+np.arange(108,250)*g['step']),y=Y(g['y0']+np.arange(15,236)*g['step']),z=np.array(g['rows'])[15:236,108:250],fill_type='OuterOffset')
bands=[]
for lvl in (0,200,1000,2500):
    ps,idx=cg.filled(lvl,9000)
    bands.append(''.join(points(p[a:b])+'Z' for p,h in zip(ps,idx) for a,b in zip(h,h[1:])))
rivers=banks['tw_rivers']['items']
streams=load('spatial/streams.json')
lines={}
for k,v in rivers.items():
    coords=[p for a,p in streams if a==v['name'] and (k!='touqian' or 24.65<p[0][1]<24.9 and p[0][0]<121.22) and (k!='zhuoshui' or p[0][1]>23.6)]
    assert coords
    lines[k]=''.join(points([(X(x),Y(y)) for x,y in p]) for p in coords)
def mapplot():
    pal=['#fafafa','#dedede','#bababa','#818181'] if bw else ['#d8edd2','#93c2a5','#eac590','#b67a57']
    for i,d in enumerate(bands):
        if blank and i:continue
        path(d,'white' if blank else pal[i],ink if not i else 'none',1.3,'fill-rule="evenodd"')
    if key=='tw-waterways' and not blank:
        for d in lines.values():path(d,stroke=blue,w=2.7,extra='stroke-linecap="round"')
    t(100,143,'北',22,'middle',True)
    path('M100 153l-11 34 11 -7 11 7Z',ink)
    path('M78 651h143v10H78Z','white',ink)
    path('M78 651h71.5v10H78Z',ink)
    t(149,641,'100 公里',18,'middle')
    if blank:return
    for i,h in enumerate([0,200,1000,2500]):
        x=795+85*i
        path(f'M{x} 634h85v18h-85Z',pal[i],ink,1)
        t(x,676,h,16,'middle')
    t(965,621,'高程分層下限（公尺）',18,'middle')
    for num,(k,left,y) in enumerate(layout,1):
        v=vals[k]
        x0,y0=X(v['ll'][0]),Y(v['ll'][1])
        end=369 if left else 830
        x=end-20 if left else end+20
        align='end' if left else 'start'
        d=f'M{x0},{y0}L{end+(48 if left else -48)},{y}H{end}'
        path(d,stroke='white',w=4)
        path(d,stroke=ink,w=1.5)
        color=blue if key=='tw-waterways' else red
        if key=='tw-ranges':
            path(f'M{x0} {y0-9}l-8 15h16Z',color,'white',1.6)
        else:
            add(f'<circle cx="{x0}" cy="{y0}" r="{3 if key=="tw-waterways" else 6}" fill="{color}" stroke="white" stroke-width="1.5"/>')
        name=v['name']
        t(x,y+8,name if full else f'{num:02}',26,align,True,color)
        if full and key!='tw-waterways':
            detail=v['source'].split()[-1].replace('GeoNames1668339','臺北')
            t(x,y+36,detail,18,align)
    if key=='tw-waterways':
        path('M848 545h57',stroke=blue,w=3)
        t(920,552,'選錄河段',19)
layouts=[
('tw-ranges','臺灣五大山脈與代表山峰','tw_ranges',[('snow',1,220),('ali',1,367),('jade',0,345),('coast',0,496),('central',1,545)],'代表山峰用於定位山脈，未必是最高峰。分層設色呈現高程，無法界定山脈範圍。'),
('tw-lowlands','臺灣主要平原與盆地','plain',[('taipei',0,150),('east',0,246),('taichung',1,275),('puli',0,375),('west',1,419),('south',1,542)],'平原與盆地採區內代表位置定位。高程相近的地區可能分屬不同地形區。'),
('tw-waterways','臺灣主要河川與地勢','tw_rivers',[('tamsui',0,149),('touqian',1,171),('lanyang',0,237),('daan',1,245),('dajia',1,315),('zhuoshui',1,390),('hualien',0,329),('xiuguluan',0,406),('zengwen',1,462),('beinan',0,485),('gaoping',1,542)],'依河名與位置選取 11 條河川的部分河段，圓點僅供定位。支流和上游異名河段未完整呈現。')]
base='https://doi.org/10.25921/fd45-gt74'
for key,title,group,layout,limit in layouts:
    vals=banks[group]['items'].copy()
    if group=='plain':vals.update(banks['basin']['items'])
    water=group=='tw_rivers'
    url='https://data.gov.tw/dataset/25780' if water else 'https://download.geonames.org/export/dump/TW.zip'
    credit=('經濟部水利署 RIVERLIN（政府資料開放授權條款第 1 版）' if water else 'GeoNames TW（CC BY 4.0）及 GeoTeachAI 教學定位點')+'　／　NOAA NCEI ETOPO 2022（60 角秒）'
    rows=[['圖號','名稱','定位參照','東經（度）','北緯（度）']]
    for n,(k,*_) in enumerate(layout,1):
        v=vals[k]
        rows.append([n,v['name'],v['source'],*v['ll']])
    draw(key,title,url,credit,limit,rows,mapplot,[base,'https://hch-stack.github.io/GeoTeachAI/workshop/banks.json'])

forms=[['A','山谷','線彎向高處，谷底低於兩側。'],['B','山脊','線凸向低處，脊線高於兩側。'],['C','鞍部','兩峰間的低處，兩側各向下傾。'],['D','陡崖','線極密，短距離內高差很大。']]
def shapes():
    t(50,125,'等高距 100 公尺　／　數字為假設高程（公尺）',20)
    for j,(idx,name,hint) in enumerate(forms):
        x=60+575*(j%2)
        y=166+273*(j//2)
        add(f'<g transform="translate({x},{y})">')
        path('M0 0H510V201H0Z','white' if bw else '#f9f6ee','#aaa',1)
        if j<2:
            for h in range(4):
                p=20+38*h+(44 if j==0 else 0)
                q=p+(-44 if j==0 else 44)
                path(f'M0 {p}H137L255 {q}L373 {p}H510',stroke=red,w=2.5)
                if not blank:t(51,p+6,400-100*h,17,'middle',True,halo=True)
            if not blank:
                path('M255 7V187',stroke=blue,w=3,extra='stroke-dasharray="7 5"' if j else '')
                if j==0:path('M246 176l9 15 9-15Z',blue)
        if j==2:
            for h,d in enumerate(['M15 100C15 -12 157 2 218 29Q255 45 292 29C353 2 495 -12 495 100S353 212 292 171Q255 155 218 171C157 212 15 212 15 100Z',
                 'M48 100C48 9 163 28 218 62Q255 86 292 62C347 28 462 9 462 100S347 172 292 138Q255 114 218 138C163 172 48 191 48 100Z']):
                path(d,stroke=red,w=2)
                if not blank:t(255,43+33*h,300+100*h,16,'middle',True,halo=True)
            for m in (144,366):
                for r in (65,30):add(f'<ellipse cx="{m}" cy="100" rx="{r}" ry="{r*.65}" fill="none" stroke="{red}" stroke-width="2"/>')
                if not blank:t(m,106,600,16,'middle',True,halo=True)
            if not blank:t(255,107,'×',18,'middle',True,blue)
        if j==3:
            for h,v in enumerate([60,164,225,230,235,240,245,305,440]):
                path(f'M{v} 0q35 47 8 108t4 93',stroke=red,w=2.5)
                if h in [0,1,7,8] and not blank:t(v+14,62,900-100*h,17,'middle',True,halo=True)
        if not blank:t(0,235,idx+('　'+name if full else ''),23,b=True)
        if full:t(162,235,hint,19)
        add('</g>')
draw('contour-forms','等高線的形狀與疏密','https://www.saskoer.ca/geolmanual/chapter/overview-of-topographic-maps/',
     'GeoTeachAI 原繪　／　判讀依據　Introductory Physical Geology Laboratory Manual, Ch. 7',
     '四幅為獨立示意圖，未按比例繪製。等高線密集表示陡坡，是否為斷崖仍須其他資料確認。',
     [['圖號','地形','形態說明（概念示意）']]+forms,shapes,geo=False)

features=[['A','河階','舊河床或氾濫平原殘留於現今河道上方。'],['B','沖積扇','河流出山後坡度減緩，砂礫堆積成扇狀。'],
          ['1','階面','河階頂部相對平坦的地表。'],
          ['2','階崖','階面邊緣的陡坡。'],
          ['3','現今河道','目前河水流經的位置。'],
          ['4','扇頂','沖積扇靠近山口的上端。'],
          ['5','扇端','沖積扇向外展開的下端。']]
def riverforms():
    for i,(code,name,hint) in enumerate(features[:2]):
        x=60+i*575
        t(x,153,('橫剖面' if not i else '平面圖')+('　／　'+code if not blank else ''),24,b=True)
        if full:
            t(x,620,name,28,b=True,c=red)
            t(x,663,hint,21)
    path('M600 124V675',stroke='#aaaaaa',w=1)
    path('M60 216L132 365H244L277 469H300L310 498H350L360 469H405L432 365H495L570 240V546H60Z','white' if blank else sand,ink,3)
    path('M60 272L124 400H230L254 490L291 506H364L420 483L446 400H512L570 310V546H60Z','white' if blank else green,ink,1.5)
    path('M304 480H356L350 498H310Z',blue)
    path('M132 365H244 M432 365H495',stroke=red,w=6)
    if not blank:
        path('M188 356V301H225 M384 347H418L432 392 M330 468V431',stroke=ink)
        for x,y,s,c in [(188,287,'階面','1'),(381,337,'階崖','2'),(330,420,'現今河道','3')]:t(x,y,s if full else c,20,'middle',True)
    path('M640 191H862Q841 260 878 328L687 382L640 356Z M902 191H1140V355L1096 382L900 328Q866 254 902 191Z','white' if blank else green,ink)
    path('M889 312Q975 366 1131 475Q906 630 649 475Q810 362 889 312Z','white' if blank else sand,red,2)
    for d in ['M888 305Q898 382 770 421L693 495','M888 312Q938 359 981 387T1081 501','M890 321Q947 417 871 510L851 548']:
        path(d,stroke=ink,w=2,extra='stroke-dasharray="7 7"')
    path('M883 191Q851 254 889 312C883 386 982 407 942 484L956 549',stroke=blue,w=6)
    if not blank:
        path('M880 246l-9 18-9-18Z',blue)
        path('M886 310L976 275H1011 M972 536L1050 552',stroke=ink)
        t(1020,281,'扇頂' if full else '4',21,b=True)
        t(1059,560,'扇端' if full else '5',21,b=True)
        t(729,218,'山地',20,'middle')
        t(1014,218,'山地',20,'middle')
        if full:t(786,588,'虛線表示可能的舊河道',18)
draw('fluvial-forms','河階與沖積扇的地形特徵','https://opentextbc.ca/physicalgeology2ed/chapter/13-3-stream-erosion-and-deposition/',
     'GeoTeachAI 原繪　／　概念參考　S. Earle, Physical Geology, 2nd ed., Ch. 13',
     '圖形未按比例繪製。左圖為河流下切後留下的一對河階，右圖呈現不同時期河道可能擺動的範圍。',
     [['圖號','地形','形成概念（示意）']]+features,riverforms,['https://opentextbc.ca/physicalgeology2ed/chapter/13-4-stream-types/'],False)
(D/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
