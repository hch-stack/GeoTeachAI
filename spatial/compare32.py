"""Comparison of a fixed station cohort or inland epicenters."""
import json,statistics
from pathlib import Path
if __package__:from . import zones,analyze
else:import zones,analyze
ROOT=Path(__file__).resolve().parent
def compare(a,b,k,m=0):
    if a==b or not 0<=m<=12:raise ValueError('請選兩個不同地區及有效月份')
    if k=='quakes':
        if zones._record(a)[0]!=zones._record(b)[0]:raise ValueError('請選相同層級的兩地')
        fs=analyze.load('quakes')['features']
        rows=[]
        for name in (a,b):
            counts={'inside':[],'boundary':[],'outside':[]}
            for f in fs:counts[zones.classify(name,*f['geometry']['coordinates'])].append(f['properties']['id'])
            rows.append(dict(region=name,value=len(counts['inside']),events=counts['inside'],excluded_boundary=counts['boundary'],boundary=zones.source(name)))
        return dict(rows=rows,method='USGS 2020–2024 UTC 規模 ≥6，簡化區界內震央起數，排除邊界。沿海地震可能落在區外，不能推論風險。',source=analyze.INDEX[k].get('source'))
    d=json.loads((ROOT/'month32.json').read_bytes())
    j=['rain','temperature','wind'].index(k)
    if not m and j:raise ValueError('均溫與風速請指定月份')
    years=['2023','2024','2025'] if m else ['2023','2024']
    rows=[]
    for name in (a,b):
        sites=[s for s in d['sites'] if s['county']==name]
        if not sites:raise ValueError('月報比較請選臺灣縣市')
        series={}
        for s in sites:
            vals=[[s['months'].get(f'{y}-{i:02}',[None]*3)[j] for i in ([m] if m else range(1,13))] for y in years]
            if all(None not in v for v in vals):series[s['id']]=[round(sum(v),3) for v in vals]
        rows.append(dict(region=name,values=[round(statistics.mean(v[i] for v in series.values()),2) if series else None for i in range(len(years))],used=len(series),total=len(sites),stations=series))
    return dict(rows=rows,years=years,method=(str(m)+' 月 '+d['fields'][j] if m else '年雨量 mm（2025 年 9 月大批旗標待查，全年暫不比較）')+'。各縣市所列年份同一批資料齊全站等權平均，非面積平均。無合格站則無值。'+d['limits'],source=d['source'],official=d['official'])

def cover_url(x,y):
    import math
    if not (-180<=x<180 and -90<y<90):raise ValueError('座標超出範圍')
    w,s=math.floor(x/3)*3,math.floor(y/3)*3
    tile=f'{"N" if s>=0 else "S"}{abs(s):02}{"E" if w>=0 else "W"}{abs(w):03}'
    return (f'https://planetarycomputer.microsoft.com/api/data/v1/item/point/{x},{y}'
            f'?collection=esa-worldcover&item=ESA_WorldCover_10m_2021_v200_{tile}&assets=map')

def cover_result(x,y,url,doc):
    vals=doc.get('values')
    if (url!=cover_url(x,y) or doc.get('coordinates')!=[x,y] or doc.get('band_names')!=['map_b1']
        or not isinstance(vals,list) or len(vals)!=1 or type(vals[0]) not in (int,float)
        or vals[0] not in (10,20,30,40,50,60,70,80,90,95,100)):
        raise ValueError('土地覆蓋缺值或位置、分類不符')
    meta=analyze.INDEX['cover']
    return dict(code=int(vals[0]),label=meta['classes'][str(int(vals[0]))],source=url,credit=meta['credit'],period=meta['period'])
