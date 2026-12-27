"""Rebuild AI-readable records from pinned point tables and 3x3 terrain neighborhoods."""
from pathlib import Path
import json
from collections import Counter
if __package__:from . import explore,fieldwork,area35
else:import explore,fieldwork,area35
ROOT=Path(__file__).parent
def records():
    inputs={k:(u,v,h) for k,u,v,h in json.loads((ROOT/'elev35.json').read_bytes())}
    covers={g['card']:g for g in explore.load('cover')}
    for item in explore.load('rock'):
        key=item['card']
        u,v,h=inputs[key]
        x,y=item['x'],item['y']
        terrain=dict(zoom=12,left=u-1,top=v-1,width=3,height=3,values=h,nodata=-32768)
        soil=dict(clay_pct=item['clay'][0],sand_pct=item['sand'][0],ph=item['phh2o'][0],soc_gkg=item['soc'][0])
        channel='streams' if key=='ZS01' else 'rivers'
        row=area35.join(x,y,terrain,channel,soil,item['cover'])
        assert row['elevation_m']==h[4]
        grid=covers[key]
        counts=Counter(v for r in grid['rows'] for v in r)
        valid=sum(counts.values())-counts[0]
        urls=sorted({f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{i//256}/{j//256}.png' for i in range(u-1,u+2) for j in range(v-1,v+2)})
        soil_url=next(url for url in explore.spec['soil']['source'] if f'lon={x}&lat={y}&' in url)
        row.update(id=key,name=item['name'],cover_code=item['cover_code'],window=dict(valid=valid,missing=counts[0],counts=counts,west_center=grid['x0'],south_center=grid['y0'],step=grid['step']),sources=dict(soil=soil_url,cover=grid['source'],terrain=urls,river=explore.spec[channel]['source']))
        yield row
def build():
    rows=list(records())
    doc=dict(comparison=compare(rows),method='同點查值，非區域平均。Mapzen Terrarium z12 取整公尺，四鄰格中央差分估坡度。距最近收錄河線以局部平面近似。臺灣水利署搜尋 100 km、世界 Natural Earth 主要河線與湖心線搜尋 500 km 內，查無值為 null。土壤為 SoilGrids 表層 0–5 cm 模型。土地覆蓋為 ESA WorldCover 2021；window 為鄰近 120×120 格計數，0 缺值。圖層年代及精度有別，不能推論因果。',credits=[explore.spec[k]['credit'] for k in ['soil','cover','streams','rivers']]+[fieldwork.TERRAIN_CREDIT],classes=explore.spec['cover']['classes'],rows=rows)
    (ROOT/'points35.json').write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')))
    lines=[doc['method'],'完整來源及署名 https://hch-stack.github.io/GeoTeachAI/spatial/points35.json','卡號｜樣點｜經度｜緯度｜高程 m｜坡度 °｜距河線 km｜黏土 %｜pH｜有機碳 g/kg｜土地覆蓋｜鄰近樹木格／有效格']
    for r in rows:
        s=r['soil_0_5cm'];w=r['window']
        lines.append('｜'.join('缺值' if a is None else str(a) for a in [r['id'],r['name'],r['lon'],r['lat'],r['elevation_m'],r['slope_deg'],r['river_km'],s['clay_pct'],s['ph'],s['soc_gkg'],r['cover'],str(w['counts'][10])+'/'+str(w['valid'])]))
    c=doc['comparison']
    lines+=['',c['method'],'排除 '+str(c['excluded'])]
    for k,r in c['groups'].items():
        lines.append(('≤100 km' if k=='near' else '>100 km')+f"｜{r['n']} 點｜海拔 {r['elevation_m_median']} m｜坡度 {r['slope_deg_median']}°｜黏土 {r['clay_pct_median']}%｜pH {r['ph_median']}｜覆蓋點數 {dict(r['cover'])}")
    (ROOT/'points35.txt').write_text('\n'.join(lines)+'\n')


def compare(rows):
    from statistics import median
    samples=[r for r in rows if r['river_layer']=='rivers' and r['river_km'] is not None]
    groups={}
    for name,subset in [('near',[r for r in samples if r['river_km']<=100]),('far',[r for r in samples if r['river_km']>100])]:
        groups[name]=dict(n=len(subset),ids=[r['id'] for r in subset],
          elevation_m_median=median(r['elevation_m'] for r in subset),
          slope_deg_median=round(median(r['slope_deg'] for r in subset),4),
          clay_pct_median=round(median(r['soil_0_5cm']['clay_pct'] for r in subset),3),
          ph_median=round(median(r['soil_0_5cm']['ph'] for r in subset),3),
          cover=Counter(r['cover'] for r in subset))
    return dict(method='以距 Natural Earth 主要河線及湖心線 ≤100 km、>100 km 分組。100 km 僅示範，非自然分界。數值用中位數，土地覆蓋用點數。非隨機樣本，不代表全球，不推因果。',groups=groups,
        excluded={r['id']:('河網來源不同' if r['river_layer']!='rivers' else '500 km 搜尋內無可用距離') for r in rows if r not in samples})

if __name__=='__main__':build()
