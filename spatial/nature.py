"""Shared CPython and Pyodide calculations. Coordinates are longitude, latitude."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from html import escape
import json
if __package__:
    from . import analyze as a
else:
    import analyze as a

REGIONS={'tw':'臺灣','bd':'孟加拉周邊','aus':'澳洲','south':'南美洲'}
DEPTHS=['0–5','5–15','15–30']
WARN='氣候為 2001–2025 格網月平均，非氣象站。高程為最近格心，可落在海中。距離只對圖上主要河段及湖心線量測，不代表最近河岸或洪災風險。'
LAND='土壤是模型估計。土地覆蓋為 2021 年局部視窗，格數比例不等於面積比，不能判斷作物或土地用途。'

def extent(grid):
    step=grid['step']
    w,s=grid['x0']-step/2,grid['y0']-step/2
    return [round(v,9) for v in (w,s,w+step*len(grid['rows'][0]),s+step*len(grid['rows']))]

@lru_cache(None)
def sites(key):
    rows={}
    for p in a.select('climate',[key,'basins' if key=='tw' else 'rivers'],extent(a.load(key))):
        xy=p['lon'],p['lat']
        if xy in rows:
            if any(rows[xy][f]!=p[f] for f in ['temp_c','rain_mm_day']):
                raise ValueError('同位置資料衝突')
            rows[xy]['card']+='、'+p['card']
        else:rows[xy]=p
    return list(rows.values())

def region(key,month):
    if key not in REGIONS or month not in range(1,13):raise ValueError('不支援的地區或月份')
    return [[p['name'],p['card'],p['lon'],p['lat'],round(p[key+'_m'],1),
             ('、'.join(b['name'] for b in p['basins'] if not b['review'] and b['status']=='inside') or '待核') if key=='tw' else round(p['rivers_km'],1),p['temp_c'][month-1],p['rain_mm_day'][month-1]] for p in sites(key)]

def land(key,depth):
    if depth not in range(3):raise ValueError('不支援的深度')
    tile=next(t for t in a.load('cover') if t['card']==key)
    counts=Counter(v for row in tile['rows'] for v in row)
    missing=counts.pop(0,0)
    valid=sum(counts.values())
    if not valid:raise ValueError('無有效格')
    names=a.INDEX['cover']['classes']
    freq=[[names[str(k)],n,round(n*100/valid,2)] for k,n in sorted(counts.items(),key=lambda pair:(-pair[1],pair[0]))]
    row=[]
    if key!='TC':
        p,=a.select('soil',[],card=key)
        point=a.sample(tile,p['lon'],p['lat'])
        row=[p['name'],p['lon'],p['lat'],names.get(str(point),'缺值')]+[p[f][depth] for f in ('phh2o','clay','sand','soc')]
    return dict(point=row,classes=freq,valid=valid,missing=missing)

def render(key,option):
    if __package__:from .map_layers import draw
    else:from map_layers import draw
    if key in REGIONS:
        values=region(key,option)
        hydro='流域' if key=='tw' else '河段與湖心線'
        title=f'{REGIONS[key]}｜地形、{hydro}與 {option} 月氣候樣點'
        svg=draw([key,'basins' if key=='tw' else 'rivers','climate'],extent(a.load(key)),title)
        w,s,e,n=extent(a.load(key))
        scale=min(1000/(e-w),620/(n-s))
        svg=svg.replace(' · '+str(len(list(a.select('climate',[],(w,s,e,n)))))+' 筆',' · '+str(len(values))+' 個位置')
        extra='<g font-size="15" fill="#163d3b">'
        # Number points and show their actual month-specific values in the download.
        extra+='<text x="515" y="113" data-part="legend">2001–2025　地名　氣溫 °C　日均降水 mm</text>'
        for i,(name,_,lon,lat,*rest) in enumerate(values,1):
            x=40+(lon-w)*scale
            y=85+(n-lat)*scale
            extra+=f'<text x="{x+5:.1f}" y="{y-4:.1f}" stroke="white" stroke-width="3" paint-order="stroke">{i}</text>'
            extra+=f'<text x="515" y="{115+28*i}">{i}<tspan data-part="place">　{escape(name)}</tspan><tspan data-part="value">　{rest[-2]}　{rest[-1]}</tspan></text>'
        side=round((e-w)*scale)+65
        extra=extra.replace('<text x="515"',f'<text x="{side}"')
        svg=svg.replace('width="1080"',f'width="{max(1080,side+400)}"')
        svg=svg.replace('</svg>',extra+'</g></svg>')
    else:
        values=land(key,option)
        title='臺中｜2021 土地覆蓋' if key=='TC' else values['point'][0]+'｜2021 土地覆蓋與土壤樣點 '+DEPTHS[option]+' cm · pH '+str(values['point'][4])
        tile=next(t for t in a.load('cover') if t['card']==key)
        svg=draw(['cover'] if key=='TC' else ['cover','soil'],extent(tile),title,card=key)
    return json.dumps(dict(values=values,svg=svg),ensure_ascii=False)

def build(base):
    root=Path(__file__).resolve().parent
    catalog=[]
    index=['GeoTeachAI 自然地理｜引用本站預先計算，註明地區、月份或深度。每份摘要都附有瀏覽器製圖網址。',WARN,LAND,'來源與圖層說明 '+base+'layers.json']
    for key in list(REGIONS)+[t['card'] for t in a.load('cover')]:
        climate=key in REGIONS
        label=REGIONS[key] if climate else ('臺中' if key=='TC' else land(key,0)['point'][0])
        path='focus-'+key+'.txt'
        heading=['地名','卡號','經度','緯度','格心高程 m','至河段或湖心線 km','氣溫 °C','日均降水 mm'] if climate else ['地名','經度','緯度','所在格','pH','黏土 %','砂 %','有機碳 g/kg']
        if key=='tw':heading[5]='水利署流域'
        warning=('臺灣用水利署流域界線，流域不等於河道。'+WARN.split('距離')[0]) if key=='tw' else WARN if climate else LAND
        lines=[label+'｜'+key,warning,'來源 '+base+'layers.json']
        layers=[key,'climate','basins' if key=='tw' else 'rivers'] if climate else (['cover'] if key=='TC' else ['soil','cover'])
        lines.extend(a.INDEX[k]['credit'] for k in layers)
        options=[]
        for i in (range(1,13) if climate else range(1 if key=='TC' else 3)):
            title=f'{i} 月' if climate else ('僅土地覆蓋' if key=='TC' else DEPTHS[i]+' 公分')
            values=region(key,i) if climate else land(key,i)
            options.append(dict(id=i,title=title,values=values))
            lines+=['',title+' '+base+f'nature.html?area={key}&view={i}']
            rows=values if climate else [values['point']] if values['point'] else []
            if rows:lines+=[' | '.join(heading)]+[' | '.join('缺值' if x is None else str(x) for x in r) for r in rows]
            if not climate:
                lines+=['有效格 '+str(values['valid'])+'，缺值格 '+str(values['missing']),'地表 | 格數 | 有效格占比 %']+[' | '.join(map(str,r)) for r in values['classes']]
        index.append(('地形、河川與氣候 ' if climate else '土地覆蓋 ' if key=='TC' else '土壤與土地覆蓋 ')+label+' '+base+path)
        (root/path).write_text('\n'.join(lines)+'\n')
        catalog.append(dict(key=key,label=label,heading=heading,warning=warning,layers=layers,options=options,summary=base+path))
    (root/'nature.txt').write_text('\n'.join(index)+'\n')
    (root/'nature.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':'))+'\n')
