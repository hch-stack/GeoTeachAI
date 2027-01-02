"""Offline reproducible charts. Optional: python standard/atmos/build.py --extract ZIP
ZIP from https://ndownloader.figshare.com/files/61012822 (Beck et al., CC BY 4.0).
Only re-extraction requires Pillow. kg05.txt retains original class numbers in base 31.
"""
from pathlib import Path
from math import radians, sin, cos, sqrt, atan2, degrees
from itertools import groupby
from html import escape
import json, csv, hashlib, sys
from xml.etree import ElementTree as ET
D=Path(__file__).resolve().parent
root=D.parents[1]
def load(p):return json.loads((root/p).read_bytes())
if '--extract' in sys.argv:
    import zipfile,io
    from PIL import Image
    z=Path(sys.argv[-1])
    assert hashlib.sha256(z.read_bytes()).hexdigest()=='bb84453d4541f1a0bc5a804ead83f483c19ce70f16a5197f6d3a7b6a63e65562'
    with zipfile.ZipFile(z) as archive:
        img=Image.open(io.BytesIO(archive.read('1991_2020/koppen_geiger_0p5.tif')))
        assert img.size==(720,360)
        (D/'kg05.txt').write_text(''.join(''.join('0123456789ABCDEFGHIJKLMNOPQRSTU'[img.getpixel((x,y))] for x in range(720))+'\n' for y in range(360)))
raw=(D/'kg05.txt').read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=='01e6e2a28bce8e5201198686e839a0944639c5462c3ef51f87167322e02b64b8'
items=[]
def register(key,title,source,url,limit,codes,category='實證地圖',tw=False):
    items.append(dict(id=key,title=title,unit='臺灣氣候' if tw else '全球氣候',source=source,url=url,limit=limit,codes=codes.split(),category=category,level='必備'))
def save(rows):
    with (D/(items[-1]['id']+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)
def text(x,y,s,size=19,anchor='start',bold=False,c='inherit'):
    a.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{700 if bold else 400}" fill="{c}">{escape(str(s))}</text>')
def path(d,c='#bbb',w=1,fill='none',extra=''):
    a.append(f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w}" {extra}/>')
def arrow(x,y,u,v,c):
    path(f'M{x} {y} L{u} {v}',c,3)
    path('M0 0L-13 -6V6Z','none',0,c,f'transform="translate({u} {v}) rotate({degrees(atan2(v-y,u-x))})"')
def publish(render,subtitle):
    global a,bw,blank,full
    item=items[-1]
    for mode in ('','-bw','-practice','-blank'):
        bw=bool(mode);blank=mode=='-blank';full=mode in ('','-bw')
        a=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1080" viewBox="0 0 1600 1080" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif" fill="#181818" role="img" xml:lang="zh-Hant">',
           '<title>'+item['title']+'</title><rect width="1600" height="1080" fill="white"/>']
        text(48,58,item['title'],34,bold=True)
        text(1552,55,subtitle,22,'end')
        path('M48 84H1552','#444',2)
        render()
        path('M48 965H1552','#444',2)
        text(48,1007,item['limit'],20)
        text(48,1047,'資料來源　'+item['source'],18)
        svg='\n'.join(a)+'</svg>'
        ET.fromstring(svg)
        (D/(item['id']+mode+'.svg')).write_text(svg,encoding='utf-8')

register('koppen','全球氣候類型分布｜柯本五大類','Beck et al. (2023) · doi.org/10.6084/m9.figshare.21789074.v2 · CC BY 4.0｜GeoTeachAI 合併細類並製圖。',
'https://api.figshare.com/v2/articles/21789074/versions/2','依氣溫與降水將 30 個細類合併為五大類。白色為海洋或無資料。0.5° 格網可能略去小島及局部高山氣候。','地Ba-Ⅴ-3 地Ba-Ⅴ-4')
classes='0'+'A'*3+'B'*4+'C'*9+'D'*12+'E'*2
grid=[''.join(classes[int(v,31)] for v in row) for row in raw.splitlines()]
assert len(grid)==360 and all(len(row)==720 for row in grid)
save([['格心緯度（北正南負）／格心經度（東正西負），0 為無資料']+[x*.5-179.75 for x in range(720)]]+[[89.75-y*.5]+list(row) for y,row in enumerate(grid)])
def world():
    palette=['#232323','#bebebe','#666666','#999999','#e5e5e5'] if bw else ['#137651','#efb451','#8cca7c','#7777b2','#c6e8f3']
    chunks={c:[] for c in 'ABCDE'}
    for j,row in enumerate(grid):
        x=80
        for c,group in groupby(row):
            n=len(list(group))*2
            if c!='0':chunks[c].append(f'M{x} {112+j*2}h{n}v2h-{n}Z')
            x+=n
    a.append('<g shape-rendering="crispEdges">')
    for i,(c,d) in enumerate(chunks.items()):path(''.join(d),'none',0,'#e8e8e8' if blank else palette[i])
    a.append('</g>')
    for i in range(-150,180,30):
        x=800+i*4
        path(f'M{x} 112v720','#888',.8,extra='stroke-dasharray="4 6"')
        text(x,858,str(abs(i))+'°'+('W' if i<0 else 'E' if i else ''),17,'middle')
    for i in range(-60,61,30):
        y=472-4*i
        path(f'M80 {y}h1440','#777',1,extra='stroke-dasharray="7 6"')
        text(72,y+6,str(abs(i))+'°'+('N' if i>0 else 'S' if i else ''),17,'end')
    path('M80 112h1440v720H80Z','#555')
    if not blank:
        for j,label in enumerate(['熱帶','乾燥','溫帶','冷帶','寒帶']):
            x=125+286*j
            path(f'M{x} 896h52v28h-52Z','#444',1,palette[j])
            text(x+68,919,'ABCDE'[j]+('　'+label+'氣候' if full else '　________'),23,bold=True)
publish(world,'1991–2020 年　／　等經緯度投影')

register('wind-cells','行星風系與三圈環流','英國氣象局 Met Office · Global circulation patterns｜GeoTeachAI 整理繪製。',
'https://www.metoffice.gov.uk/weather/learn-about/weather/atmosphere/global-circulation-patterns',
'理想化的緯向平均模型。氣壓帶位置會隨季節移動，地形與海陸分布也會改變局部風向。','地Ba-Ⅴ-2','理論模型')
winds=['極地東風','盛行西風','東北信風','東南信風','盛行西風','極地東風']
cells=['極地環流','費雷爾環流','哈德里環流']
cells+=cells[::-1]
levels=['90°N','60°N','30°N','0°','30°S','60°S','90°S']
belts=['極地高壓','副極地低壓','副熱帶高壓','赤道低壓','副熱帶高壓','副極地低壓','極地高壓']
to=['西南','東北','西南','西北','東南','西北']
save([['北界','南界','北界氣壓','南界氣壓','近地面風系','吹向','環流']]+[[levels[i],levels[i+1],belts[i],belts[i+1],winds[i],to[i],cells[i]] for i in range(6)])
def wind():
    cold,warm=('#333','#555') if bw else ('#0d6487','#ad4028')
    for x,label in [(260,'近地面風向（上北、右東）'),(660,'緯度與氣壓帶'),(1150,'南北向垂直剖面（左為地表、右為高空）')]:
        text(x,129,label,24,'middle',True)
    for j,y in enumerate(range(183,928,124)):
        path(f'M55 {y}H510M817 {y}H1510','#999',1,extra='stroke-dasharray="6 5"')
        text(530,y+7,levels[j],21)
        if full:
            text(640,y+7,belts[j],23,bold=True)
            text(1520,y+7,'下沉' if j%2==0 else '上升',18,'middle',True,cold if j%2==0 else warm)
        if blank:continue
        if j%2==0:arrow(1430,y,853,y,cold)
        else:arrow(853,y,1430,y,warm)
        if j==6:break
        dy=1 if j%2==0 else -1
        dx=1 if j in (1,4) else -1
        for x in (107,205):
            arrow(x-dx*31,y+62-dy*32,x+dx*31,y+62+dy*32,cold)
        for x,m in [(853,dy),(1430,-dy)]:
            arrow(x,y+62-m*52,x,y+62+m*52,cold)
        if full:
            text(352,y+70,winds[j],24,'middle',True)
            text(1140,y+70,cells[j],25,'middle',True)
        else:
            path(f'M280 {y+79}h160M1020 {y+79}h240','#666')
publish(wind,'箭頭指吹向，風名依來向　／　高度與距離未按比例')

# TWD97 TM2 zone 121, GRS80 series through fourth power of longitude offset.
def project(lon,lat):
    w,s,e,n=load('workshop/regions.json')['tw']['bounds']
    phi=radians(lat); dl=radians(lon-121)
    a0=6378137; f=1/298.257222101; q=f*(2-f)
    N=a0/sqrt(1-q*sin(phi)**2)
    T=(sin(phi)/cos(phi))**2; C=q/(1-q)*cos(phi)**2
    A=dl*cos(phi)
    M=a0*((1-q/4-3*q**2/64-5*q**3/256)*phi-(3*q/8+3*q**2/32+45*q**3/1024)*sin(2*phi)
          +(15*q**2/256+45*q**3/1024)*sin(4*phi)-35*q**3/3072*sin(6*phi))
    x=250000+.9999*N*(A+(1-T+C)*A**3/6)
    y=.9999*(M+N*sin(phi)/cos(phi)*(A**2/2+(5-T+9*C+4*C*C)*A**4/24))
    return (x-w)*720/(n-s),(n-y)*720/(n-s)
assert abs(project(120.95727,23.47)[0]-.72*252.8)<.1
assert abs(project(120.95727,23.47)[1]-.72*537.78)<.1
outline=load('workshop/tw.json')['paths']['land']
station={r['name']:r for r in load('spatial/stations.json')}
left={'淡水':32,'臺北':94,'臺中':224,'日月潭':293,'嘉義':369,'臺南':446,'高雄':530,'恆春':670}
right={'基隆':45,'宜蘭':122,'蘇澳':184,'花蓮':250,'玉山':318,'成功':415,'臺東':494,'大武':575}
def taiwan(key,title,names,indices,limits,unit):
    annual=len(indices)==1
    note='本島選站，無法推估站間分布。臺北站於 1992–1997 年間曾暫遷。'
    if unit=='°C':note+='圓點表示站值，未內插等溫線。'
    elif annual:note+='年量採原表年值。'
    else:note+='冬、夏季各取三個月的降水常年值加總。'
    register(key,title,'中央氣象署｜測站月平均值，1991–2020 年。底圖採內政部地政司村里界（2025 年）簡化。政府資料開放授權條款第 1 版。',
             load('review/C11.json')['sources'][0],note,'地Ac-Ⅳ-2',tw=True)
    field='氣溫_攝氏' if unit=='°C' else '降水量_毫米'
    data={}
    rows=[['站號','測站','期間','經度','緯度','海拔公尺']+[n+'（'+unit+'）' for n in names]]
    for k in left|right:
        r=station[k]
        assert r['period']=='1991~2020'
        data[k]=[round(sum(r[field][m] for m in idx),1) for idx in indices]
        rows.append([r['id'],k,r['period'],r['x'],r['y'],r['station_m'],*data[k]])
    save(rows)
    def maps():
        colors=(['#eee','#bcbcbc','#888','#555','#111'] if bw else
                (['#4778ad','#97c6db','#f8d982','#ea8849','#bd3e2b'] if unit=='°C' else
                 ['#ecf6fd','#a9dcdf','#60b6c3','#1e7897','#133865']))
        for j,label in enumerate(names):
            x0=(335 if annual else 205+770*j);y0=153
            text(x0+192,126,label+'（'+unit+'）',24,'middle',True)
            path(outline,'#57625f' if not bw else '#555',2,'#f6f6f6',f'transform="translate({x0} {y0}) scale(.72)"')
            arrow(x0+28,356,x0+28,306,'#222')
            text(x0+28,293,'北',18,'middle')
            for k,dy in (left|right).items():
                r=station[k];x,y=project(r['x'],r['y']);x+=x0;y+=y0
                isleft=k in left
                end=x0+(-4 if isleft else 390)
                if not blank:
                    path(f'M{x:.1f} {y:.1f}L{end} {y0+dy}','#777',1.3)
                    v=data[k][j]
                    color=colors[sum(v>=cut for cut in limits)]
                    t=k+('  '+str(v) if full else '  _____')
                    text(end+(-8 if isleft else 8),y0+dy+7,t,20,'end' if isleft else 'start',True)
                else:color='white'
                a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{color}" stroke="#222" stroke-width="1.4"/>')
        if not annual:path('M800 105V870','#bbb')
        if not blank:
            for i,c in enumerate(colors):
                x,y=(1070,338+i*70) if annual else (140+280*i,916)
                label=(f'小於 {limits[0]}' if i==0 else f'{limits[-1]} 以上' if i==4 else f'{limits[i-1]} 至未滿 {limits[i]}')
                a.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{c}" stroke="#222"/>')
                text(x+24,y+7,label,19)
            if annual:
                text(1048,273,'年降水量（mm）',25,bold=True)
                text(1048,709,'測站海拔',21,bold=True)
                for i,k in enumerate(('玉山','日月潭','臺中')):
                    text(1048,750+i*38,k+'　'+str(station[k]['station_m'])+' m',20)
    publish(maps,'中央氣象署 16 站　／　1991–2020 年常年值　／　TWD97 TM2')
taiwan('tw-month-temp','臺灣本島｜1 月與 7 月測站均溫分布',['1 月','7 月'],[(0,),(6,)],[10,16,20,28],'°C')
taiwan('tw-year-rain','臺灣本島｜年降水量分布',['年平均降水量'],[(12,)],[1800,2200,2800,3500],'mm')
taiwan('tw-season-rain','臺灣本島｜冬夏兩季降水分布',['冬季　12、1、2 月','夏季　6、7、8 月'],[(11,0,1),(5,6,7)],[150,400,800,1200],'mm')
(D/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
