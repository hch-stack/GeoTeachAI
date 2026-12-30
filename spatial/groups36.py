"""Run on the existing matched sample only, never impute missing distances."""
from statistics import median
from math import isfinite

def compare(rows, km):
    if type(km)!=int or not 1<=km<=499:
        raise ValueError('請輸入 1 至 499 的整數')
    if len(rows)!=20 or len({r['id'] for r in rows})!=20:
        raise ValueError('樣點資料不完整')
    groups=[[],[]]
    omitted=[]
    for r in rows:
        d=r['river_km']
        if r['river_layer']!='rivers' or d is None:
            omitted.append(r['id']+(' 距離缺值' if d is None else ' 河網不同'))
            continue
        vals=[r['slope_deg'],r['soil_0_5cm']['clay_pct']]
        if not all(isfinite(x) for x in [d]+vals) or not (0<=d<=500 and 0<=vals[0]<=90 and 0<=vals[1]<=100):
            raise ValueError('樣點數值有誤')
        groups[int(d>km)].append((r['id'],*vals))
    if not all(groups):
        raise ValueError('其中一組沒有樣點，請調整距離。')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 430" font-family="sans-serif" font-size="18" fill="#173c30"><rect width="640" height="430" fill="white"/>',
         f'<text data-part="title" x="22" y="36" font-size="23">距主要河線或湖心線 {km} 公里內外的樣點中位數</text>']
    for j,unit in enumerate(['坡度（度）','表層 0–5 cm 黏土（%）']):
        y=78+j*145
        svg.append(f'<text data-part="legend" x="22" y="{y}" font-weight="bold">{unit}</text>')
        values=[median(r[j+1] for r in g) for g in groups]
        for i,(v,g) in enumerate(zip(values,groups)):
            w=342*v/(max(values) or 1)
            yy=y+16+i*44
            label=['以內含等於','超過'][i]
            color=['#126858','#a75220'][i]
            svg.append(f'<text data-part="legend" x="22" y="{yy+22}">{label}<tspan data-part="value"> · {len(g)} 點</tspan></text><rect x="180" y="{yy}" width="{w}" height="28" fill="{color}"/><text data-part="value" x="{190+w}" y="{yy+22}">{v:.3f}</text>')
    svg.append('<text x="22" y="369">各指標獨立縮放，長條從零起算。示例樣點不能推論因果。</text><text x="22" y="404" font-size="15">GeoTeachAI · Natural Earth / Mapzen Terrarium / ISRIC SoilGrids</text></svg>')
    notes=['、'.join(r[0] for r in g) for g in groups]+['、'.join(omitted)]
    return ''.join(svg),notes
