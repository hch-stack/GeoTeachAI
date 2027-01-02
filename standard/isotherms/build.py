"""CHELSA grid in tenths of kelvins. Retain unmasked cells in CSV to reproduce clipping."""
import csv,json
from pathlib import Path
import contourpy as cp
import numpy as np
D=Path(__file__).parent
samples=json.loads((D/'sample.json').read_bytes())
coast=json.loads(Path('outlines/geo/TWN.geojson').read_bytes())['features'][0]['geometry']['coordinates'][0][0]
def line(p):return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in p)
def text(x,y,s,size=19,anchor='start',style=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" {style}>{s}</text>'
title='臺灣本島｜一月與七月等溫線'
limit='1981–2010 年模式格網，非測站觀測。與氣象署 1991–2020 年圖期間不同，不能直接相減推論暖化。CSV 保留裁切前矩形格網。'
grids=[]
with (D/'isotherms.csv').open('w',encoding='utf-8-sig') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['latitude','first_longitude','step_degrees','month']+['celsius_'+str(i) for i in range(340)])
    for m,r in samples.items():
        a=np.array(r['values'])
        assert a.shape==(432,340) and a.min()>2500 and a.max()<3100
        z=(a*2-5463)/20
        x=r['x']+np.arange(340)*r['step']
        y=r['y']-np.arange(432)*r['step']
        assert all(x[0]<u<x[-1] and y[-1]<v<y[0] for u,v in coast)
        for lat,row in zip(y,z):writer.writerow([lat,r['x'],r['step'],m,*row])
        grids.append(cp.contour_generator(x=(x-119.5)*170,y=(25.5-y)*170,z=z,fill_type='OuterOffset'))
levels=[-10,0,5,10,15,20,25,35]
colors=['#395d95','#6c96c6','#a7cfde','#c2dfc9','#f7e297','#ecaa62','#c95936']
for mode in ['','-bw','-practice','-blank']:
    blank=mode=='-blank'
    full=mode in ('','-bw')
    shades=colors if mode=='' else ['#fafafa','#e4e4e4','#ccc','#aaa','#888','#666','#444']
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="960" viewBox="0 0 1320 960" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif" fill="#202020"><rect width="1320" height="960" fill="white"/>',
       text(50,55,title,32,style='font-weight="bold"'),text(1260,54,'1981–2010 年　／　等經緯度投影',20,'end')]
    outline=line([((lon-119.5)*170,(25.5-lat)*170) for lon,lat in coast])+'Z'
    for i,g in enumerate(grids):
        a.append(f'<g transform="translate({112+i*645} 134)"><clipPath id="tw{i}"><path d="{outline}"/></clipPath>')
        a.append(text(220,-30,['一月','七月'][i],24,'middle'))
        for j in [120,121,122]:
            X=(j-119.5)*170
            a.extend([f'<path d="M{X} 0v640" stroke="#bbb" stroke-dasharray="3 6"/>',text(X,661,f'{j}°E',16,'middle')])
        for j in range(22,26):
            Y=(25.5-j)*170
            a.extend([f'<path d="M0 {Y}h460" stroke="#bbb" stroke-dasharray="3 6"/>',text(-6,Y+5,f'{j}°N',16,'end')])
        if not blank:
            a.append(f'<g clip-path="url(#tw{i})">')
            if full:
                for lo,hi,c in zip(levels,levels[1:],shades):
                    coords,offsets=g.filled(lo,hi)
                    d=''.join(line(p[s:t])+'Z' for p,o in zip(coords,offsets) for s,t in zip(o,o[1:]))
                    if d:a.append(f'<path d="{d}" fill="{c}" fill-rule="evenodd"/>')
            for lev in levels[1:-1]:
                segments=g.lines(lev)
                if not full and lev==(15 if i==0 else 25):
                    principal=max(segments,key=len)
                    anchor=principal[len(principal)//2]
                    assert 70<anchor[0]<415 and 20<anchor[1]<595
                d=''.join(line(p) for p in segments)
                if d:a.append(f'<path d="{d}" fill="none" stroke="#222" stroke-width=".9"/>')
            a.append('</g>')
            if not full:
                a.append(text(*anchor,('15°C' if i==0 else '25°C'),17,'middle','stroke="white" stroke-width="4" paint-order="stroke"'))
        a.append(f'<path d="{outline}" stroke="#333" stroke-width="1.8" fill="none"/></g>')
    if full:
        for i,(c,s) in enumerate(zip(shades,['＜0','0–5','5–10','10–15','15–20','20–25','≥25'])):
            a+=[f'<rect x="{58+149*i}" y="822" width="38" height="22" fill="{c}" stroke="#333"/>',text(106+149*i,840,s,18)]
        a.append(text(1255,840,'°C　含下限、不含上限',17,'end'))
    a+=[text(52,887,'等溫距 5°C　｜　30 角秒格網，非測站實測。區域尺度判讀，海岸經概化。',18),text(52,927,'Karger et al. · CHELSA v2.1 · CC0　／　Natural Earth 1:50m　／　GeoTeachAI 裁切與繪製',17),'</svg>']
    (D/('isotherms'+mode+'.svg')).write_text(''.join(a))
(D/'items.json').write_text(json.dumps([dict(id='isotherms',unit='臺灣氣候',title=title,category='實證地圖',level='必備',codes=['地Ac-Ⅳ-2'],source='Karger et al. (2021) CHELSA V2.1 · 30 角秒 · CC0｜Natural Earth 1:50m',url='https://www.chelsa-climate.org/datasets/chelsa_climatologies',references=['https://doi.org/10.16904/envidat.228.v2.1'],limit=limit)],ensure_ascii=False,indent=2))
