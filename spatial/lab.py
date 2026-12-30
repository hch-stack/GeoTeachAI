"""Classify saved spherical distances and draw a map. Standard Python / Pyodide."""
import hashlib
import json
import math
from pathlib import Path
from html import escape

ROOT=Path(__file__).resolve().parent
TOPICS={'quakes':'規模 ≥ 6 地震','volcano':'重大火山噴發'}
PERIOD={'quakes':'2020–2024 UTC','volcano':'1900–2024'}
KM=(50,100,200,500)


def classify(rows,topic,year,km):
    years=['all']+([str(y) for y in range(2020,2025)] if topic=='quakes' else [])
    if topic not in TOPICS or year not in years or km not in KM:
        raise ValueError('請選支援的主題、年份和距離')
    selected=[r for r in rows if year=='all' or str(r['year'])==year]
    if not selected or any(not 0<=r['plates_km']<=20100 for r in selected):
        raise ValueError('缺少有效距離')
    near=sum(r['plates_km']<=km for r in selected)
    return dict(topic=topic,year=year,km=km,near=near,total=len(selected),
                percent=f'{100*near/len(selected):.2f}'),selected


def render(topic,year,km):
    data=json.loads((ROOT/'results.json').read_text(encoding='utf8'))
    stat,rows=classify(data['events'][topic],topic,year,km)
    if stat not in data['summary']:raise ValueError('版本不一致')
    def xy(lon,lat):return (40+(lon+180)*3,120+(90-lat)*3)
    period=PERIOD[topic] if year=='all' else year+' UTC'
    title=f'{period} 全球{TOPICS[topic]}與板塊邊界'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="820" viewBox="0 0 1160 820" font-family="sans-serif">',
         '<rect width="1160" height="820" fill="white"/>',
         f'<text data-part="title" x="40" y="50" fill="#163d34" font-size="30">{title}</text>',
         f'<text data-part="value" x="40" y="90" font-size="21">距邊界 {km} 公里內（含）共 {stat["near"]} / {len(rows)} 起事件，占 {stat["percent"]}%</text>',
         '<rect x="40" y="120" width="1080" height="540" fill="#f2f7f6"/>']
    for k,color in [('coasts','#8b9f9b'),('plates','#733b96')]:
        raw=(ROOT/(k+'.geojson')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=data['sha256'][k]:raise ValueError('圖層版本不一致')
        for f in json.loads(raw)['features']:
            g=f['geometry']
            for line in [g['coordinates']] if g['type']=='LineString' else g['coordinates']:
                path=[]
                prev=None
                for a,b in line:
                    x,y=xy(a,b)
                    path.append(('M' if prev is None or abs(a-prev)>180 else 'L')+f'{x:.2f},{y:.2f}')
                    prev=a
                svg.append(f'<path d="{"".join(path)}" fill="none" stroke="{color}" stroke-width="1.1"/>')
    for r in sorted(rows,key=lambda r:-r['plates_km']):
        x,y=xy(r['lon'],r['lat'])
        color='#ce401d' if r['plates_km']<=km else '#086889'
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="{color}" stroke="white" stroke-width=".6"><title>{escape(str(r["id"]))} · {r["plates_km"]:.2f} km</title></circle>')
    for i,(col,label) in enumerate([('#ce401d',f'≤ {km} km'),('#086889',f'超過 {km} km'),('#733b96','板塊模型邊界'),('#8b9f9b','海岸線')]):
        x=50+i*255
        svg.append(f'<rect data-part="legend" x="{x}" y="683" width="17" height="17" fill="{col}"/><text data-part="legend" x="{x+26}" y="699" font-size="19">{label}</text>')
    owner='USGS ComCat' if topic=='quakes' else 'NOAA NCEI Significant Volcanic Eruptions'
    svg.extend(['<text x="40" y="738" font-size="16">北向上 · 等距圓柱示意 · 球面最短距離 · 點位可重疊 · 接近邊界不能證明因果或預測災害</text>',
        f'<text x="40" y="771" font-size="15">{owner} · Natural Earth · PB2002 Peter Bird (2003) / Hugo Ahlenius, Nordpil via fraxen · ODC-By 1.0</text>',
        '<text x="40" y="798" font-size="15">GeoTeachAI · HgeoH　https://hch-stack.github.io/GeoTeachAI/spatial/layers.json</text></svg>'])
    return json.dumps(dict(**stat,svg=''.join(svg)),ensure_ascii=False)
