"""From project root: python standard/terrain/build.py (numpy, contourpy)."""
from pathlib import Path
import csv, hashlib, json, math
import xml.etree.ElementTree as ET
import numpy as np
import contourpy

out=Path(__file__).resolve().parent
src=out.parents[1]/'spatial'
raw=(src/'tw.json').read_bytes()
meta=json.loads((src/'layers.json').read_bytes())['tw']
assert hashlib.sha256(raw).hexdigest()==meta['sha256']
g=json.loads(raw)
z=np.asarray(g['rows'],float)
assert np.isfinite(z).all()
def lon(i):return g['x0']+g['step']*i
def lat(j):return g['y0']+g['step']*j
j=110
dx=111.32*math.cos(math.radians(lat(j)))*g['step']
items=[]
def path(a):
    return 'M'+' '.join(f'{x:.2f},{y:.2f}' for x,y in a)
def line(x,y,X,Y,c='#222222',w=2,d=''):
    add(f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d or "none"}"/>')
def label(x,y,s,n=20,anchor='start',bold=0,halo=0,c=None):
    attr='stroke="white" stroke-width="6" paint-order="stroke"' if halo else ''
    add(f'<text x="{x}" y="{y}" fill="{c or ink}" text-anchor="{anchor}" font-size="{n}" font-weight="{700 if bold else 400}" {attr}>{s}</text>')
def box(x,y,w,h,c,edge='none'):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{edge}"/>')
def dot(x,y):
    add(f'<circle cx="{x}" cy="{y}" r="5" fill="{accent}" stroke="white" stroke-width="1.5"/>')

for zoom in [False,True]:
    key='east-contours' if zoom else 'taiwan-relief'
    unit='地形判讀' if zoom else '臺灣地形'
    title='花東縱谷玉里附近的等高線與剖面' if zoom else '臺灣本島的高程分布與東西剖面'
    items.append(dict(id=key,unit=unit,title=title,category='實證地圖',level='必備',
        codes=['地Bb-Ⅴ-3'] if zoom else ['地Ab-Ⅳ-2'],source=meta['credit'],
        limit='格距約 1.7 至 1.9 公里，等高線由格網內插。剖面垂直誇大，不宜量測局部坡度或峰高。',url='https://doi.org/10.25921/fd45-gt74'))
    a,b,s,n=(187,207,98,122) if zoom else (93,249,15,236)
    L,R=(187,207) if zoom else (132,207)
    vals=z[j,L:R+1]
    assert vals.min()>0
    with (out/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['東經（度）','北緯（度）','高程（公尺，EGM2008）','剖面距西端（公里，約）'])
        for k in range(s,n+1):
            for i in range(a,b+1):
                w.writerow([round(lon(i),7),round(lat(k),7),z[k,i],round((i-L)*dx,4) if k==j and L<=i<=R else ''])
    scale=min(425/((b-a)*dx),535/((n-s)*111/60))
    X=lambda i:280+(i-(a+b)/2)*dx*scale
    Y=lambda k:392-(k-(s+n)/2)*111/60*scale
    data=z[s:n+1,a:b+1]
    cg=contourpy.contour_generator(x=X(np.arange(a,b+1)),y=Y(np.arange(s,n+1)),z=data,fill_type='OuterOffset')
    levels=[0,250,500,750,1000,1250,1500,1750,2000,2250,2500,2750,3000] if zoom else [0,200,500,1000,2000,3000]
    for mode in ('','-bw','-practice','-blank'):
        bw=mode in ('-bw','-blank')
        blank=mode=='-blank'
        full=mode in ('','-bw')
        ink='#222222' if bw else '#183342'
        accent='#101010' if bw else '#b12e46'
        pal=['#f5f5f5','#dedede','#bebebe','#999999','#757575','#505050'] if bw else ['#a1d6bd','#65b095','#f2df9f','#e5ad6e','#b86e4f','#723c43']
        svg=[]
        add=svg.append
        add('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif">')
        add(f'<title>{title}</title>')
        box(0,0,1200,800,'white')
        label(48,58,title,36,bold=1)
        label(1150,56,f'{unit}　／　北緯 {lat(j):.3f}° 剖面',21,'end')
        line(48,86,1150,86,ink,2)
        box(X(a),Y(n),X(b)-X(a),Y(s)-Y(n),'white' if bw else '#eaf5fa')
        for l,level in enumerate(levels):
            if not blank or zoom:
                col=('#ffffff' if blank else pal[min(5,l//2)] if zoom else pal[l])
                pts,idx=cg.filled(level,9000)
                for p,h in zip(pts,idx):
                    d=''.join(path(p[u:v])+'Z' for u,v in zip(h,h[1:]))
                    add(f'<path d="{d}" fill="{col}" fill-rule="evenodd"/>')
        for level in levels:
            if not zoom and level:continue
            for p in cg.lines(level):
                add(f'<path d="{path(p)}" fill="none" stroke="{ink}" stroke-width="{2 if level%1000==0 else 1}"/>')
        box(X(a),Y(n),X(b)-X(a),Y(s)-Y(n),'none',ink)
        for i in [a,b]:
            label(X(i),Y(n)-9,f'{lon(i):.3f}°E',16,'start' if i==a else 'end')
        label(X(a)+10,Y(n)+26,f'{lat(n):.3f}°N',16,halo=1)
        label(X(a)+10,Y(s)-12,f'{lat(s):.3f}°N',16,halo=1)
        arrow=X(b)-26 if zoom else X(a)+45
        label(arrow,Y(n)+52,'北',19,'middle',1,1)
        line(arrow,Y(n)+60,arrow,Y(n)+90,'white',6)
        line(arrow,Y(n)+60,arrow,Y(n)+90,ink,3)
        for h in [-7,7]:line(arrow,Y(n)+59,arrow+h,Y(n)+73,ink,3)
        km=10 if zoom else 100
        t=X(b)-km*scale-15
        box(t-3,Y(s)-23,km*scale+6,14,'white')
        box(t,Y(s)-20,km*scale,8,'white',ink)
        box(t,Y(s)-20,km*scale/2,8,ink)
        label(t+km*scale/2,Y(s)-29,f'{km} 公里',16,'middle',1,1)
        line(X(L),Y(j),X(R),Y(j),'white',6)
        line(X(L),Y(j),X(R),Y(j),accent,3,'9 4')
        marks=[(187,'A'),(199,'C'),(204,'D'),(207,'B')] if zoom else [(132,'A'),(207,'B')]
        for i,m in marks:
            dot(X(i),Y(j))
            label(X(i),Y(j)-12,m,21,'middle',1,1,accent)
        if full and not zoom:
            for i,k,txt in [(120,165,'臺灣海峽'),(225,92,'太平洋'),(139,117,'嘉南平原'),(192,156,'中央山脈')]:
                label(X(i),Y(k),txt,19,'middle',1,1)
        if zoom:
            label(280,696,'等高距 250 公尺　｜　粗線每 1,000 公尺',19,'middle')
            if not blank:
                for lv in [500,1000,1500,2000]:
                    ps=np.concatenate(cg.lines(lv))
                    px,py=min(ps,key=lambda v:(v[0]-X(198-(lv/250)))**2+(v[1]-Y({500:113,1000:117,1500:112,2000:116}[lv]))**2)
                    label(px,py+5,str(lv),17,'middle',1,1)
        else:
            for h,lv in enumerate(levels):
                x=67+h*71
                box(x,660,71,14,'white' if blank else pal[h],ink)
                label(x,695,str(lv),16,'middle')
            label(280,723,'分層設色下限（公尺）',17,'middle')
        x0,x1,y0,y1=615,1140,210,510
        top=2500 if zoom else 3500
        gx=lambda i:x0+(i-L)/(R-L)*(x1-x0)
        gy=lambda v:y1-v/top*(y1-y0)
        factor=(y1-y0)*1000/top*(R-L)*dx/(x1-x0)
        label(552,142,'A 至 B 的地形剖面',26,bold=1)
        label(1140,142,f'垂直誇大約 {factor:.1f} 倍',19,'end')
        label(615,184,'高程（公尺）',18)
        for tick in range(0,top+1,500):
            line(x0,gy(tick),x1,gy(tick),'#cccccc',1)
            label(x0-12,gy(tick)+6,str(tick),17,'end')
        for tick in range(0,int(dx*(R-L))+1,5 if zoom else 20):
            x=gx(L+tick/dx)
            line(x,y0,x,y1,'#cccccc',1,'4 4')
            label(x,y1+25,str(tick),17,'middle')
        if full:
            d=path([(gx(i),gy(z[j,i])) for i in range(L,R+1)])
            add(f'<path d="{d} L{x1},{y1} H{x0} Z" fill="{pal[1]}" opacity="0.55"/>')
            add(f'<path d="{d}" stroke="{ink}" stroke-width="3" fill="none"/>')
            for i,m in marks:
                dot(gx(i),gy(z[j,i]))
                label(gx(i),gy(z[j,i])-14,m,18,'middle',1,1,accent)
        elif not blank:
            for i in range(L,R+1,2 if zoom else 5):dot(gx(i),gy(z[j,i]))
        line(x0,y0,x0,y1)
        line(x0,y1,x1,y1)
        label(x0,570,'西',19)
        label(x1,570,'東',19,'end')
        label(875,570,'距 A 點的水平距離（公里）',19,'middle')
        if zoom:
            assert round(z[j,199])==123 and round(z[j,204])==911
        if full:
            notes=['C 點位於花東縱谷，格心高程約 123 公尺。','往東至海岸山脈 D 點，格心高程升至約 911 公尺。'] if zoom else ['西部低地向東逐漸升高，山區起伏明顯。','東側靠近海岸處，縱谷與海岸山脈相鄰。']
        else:notes=['剖面圖保留部分取樣點。' if not blank else '剖面方格紙',f'A、B 相距約 {(R-L)*dx:.1f} 公里，格心間隔約 {dx:.2f} 公里。']
        for r,note in enumerate(notes):label(555,636+37*r,note,21)
        line(48,738,1150,738,ink,1)
        label(48,774,'資料來源　NOAA NCEI  ·  ETOPO 2022  ·  60 角秒格網  ·  EGM2008',17)
        label(1150,774,('等高線由格網內插。' if zoom else '零公尺線僅供定位。')+'剖面無法呈現精細坡度。',17,'end')
        add('</svg>')
        content='\n'.join(svg)
        ET.fromstring(content)
        (out/(key+mode+'.svg')).write_text(content)
(out/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
