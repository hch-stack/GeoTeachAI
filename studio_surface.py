"""Render local south-to-north teaching grids without external projection libraries."""
import array
import base64
import bisect
import hashlib
import html
import itertools
import json
import math
import struct
import sys
import zlib

# Full cells, not administrative polygons. Coordinates are cell edges.
WINDOWS = {
    '全球': [-180,-90,180,90],
    '亞洲東部': [70,0,150,60],
    '東南亞': [90,-12,142,25],
    '喜馬拉雅山與青藏高原': [70,22,105,40],
    '中亞': [45,30,90,57],
    '非洲': [-20,-36,55,38],
    '東非': [25,-15,52,18],
    '歐洲': [-12,34,45,72],
    '北美洲中南部': [-130,7,-55,57],
    '南美洲': [-85,-57,-32,14],
    '安地斯山中段': [-82,-27,-62,-8],
    '澳洲周邊': [110,-45,157,-10],
    '日本周邊': [127,29,148,47],
    '大西洋中段': [-70,-35,10,40],
}
HEIGHTS = [-2000,0,200,500,1000,2000,4000]
TERRAIN_COLORS = 'a5cce0 e3f0f3 eef3d7 bed6a3 95ba89 e6c386 ac7956 e9dcce'.split()
COVER = {
    10:('樹木','006400'),20:('灌木','ffbb22'),30:('草地','ffec79'),40:('耕地','f392c9'),
    50:('建成區','b92e35'),60:('裸地或稀疏植被','b4b4b4'),70:('冰雪','eefaff'),
    80:('永久水體','0064c8'),90:('草本濕地','0096a0'),95:('紅樹林','00cf75'),
    100:('苔蘚及地衣','fae6a0'),0:('無資料','d7dddd'),
}
CREDIT = '© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.'
SOURCE = 'https://doi.org/10.25921/fd45-gt74'

def grid_signature(data):
    # The browser normalizes integral floats in JSON. Hash numbers as binary values.
    if 'data' in data:return hashlib.sha256(data['data'].encode()).hexdigest()
    h=hashlib.sha256(struct.pack('<ddd',data['x0'],data['y0'],data['step']))
    for line in data['rows']:h.update(struct.pack('<'+'d'*len(line),*line))
    return h.hexdigest()

def configurations():
    from pathlib import Path
    result={}
    for code,area,path in [('SURFACE22','全球與分區','spatial/relief.json'),('SURFACETW','臺灣周邊','spatial/tw.json')]:
        spacing='15 角分' if code=='SURFACE22' else '1 角分'
        label='地形與海底高程 · '+area+'（'+spacing+'）'
        credit='NOAA NCEI · ETOPO 2022 · EGM2008 · '+spacing+'取樣 · GeoTeachAI 分級'
        digest=grid_signature(json.loads(Path(path).read_text()))
        result[code]=[dict(id=code,title=region+'｜地形與海底高程',year='2022',geo='',label=label,
            metric='地表與海底高程',area=region,unit='公尺',kind='terrain',layers=[],dataPath=path,
            box=box,signature=digest,credit=credit,source=SOURCE,
            limit=spacing+'取樣，含海底及地表。負值可能是海底或陸上低地，零公尺不能視為精確海岸線。僅適合區域判讀。')
            for region,box in (WINDOWS.items() if code=='SURFACE22' else [(area,None)])]
    path='spatial/cover.json'
    result['COVER21']=[]
    for window in json.loads(Path(path).read_text()):
        key=window['card']
        name=Path('spatial/focus-'+key+'.txt').read_text().split('｜')[0]
        result['COVER21'].append(dict(id='COVER21',title=name+'局部樣區｜土地覆蓋',label='土地覆蓋 · 21 個局部樣區',
            year='2021',geo='',metric='土地覆蓋類別',area=name+'樣區',unit='格數',kind='cover',layers=[],
            dataPath=path,window=key,signature=grid_signature(window),credit=CREDIT+' CC BY 4.0 · GeoTeachAI 局部擷取並轉列。',
            source='https://doi.org/10.5281/zenodo.7254221',
            limit='ESA WorldCover v200，0.01° × 0.01° 樣區，格數比不等同面積比。不能代表整個地區，也不能辨識作物或土地用途。'))
    return result

def grid_for(cfg,data):
    key=cfg['id']
    if key=='SURFACE22':
        if cfg['box']!=WINDOWS.get(cfg['area']) or [data[k] for k in ('x0','y0','step','width','height','nodata')]!=[-179.875,-89.875,.25,1440,720,-32768]:
            raise ValueError('地形範圍或間距不符。')
        if cfg['signature']!=grid_signature(data):raise ValueError('格網資料版本不符。')
        raw=array.array('h',zlib.decompress(base64.b64decode(data['data'])))
        if sys.byteorder!='little':raw.byteswap()
        if len(raw)!=1440*720:raise ValueError('格網不完整。')
        w,s,e,n=cfg['box']
        return [raw[i*1440+4*(w+180):i*1440+4*(e+180)] for i in range((s+90)*4,(n+90)*4)],(w,s,e,n)
    if key=='COVER21':
        selected=[g for g in data if g['card']==cfg['window']]
        if len(selected)!=1:raise ValueError('找不到唯一樣區。')
        data=selected[0]
        nx,ny,step=120,120,1/12000
    elif key=='SURFACETW':
        nx,ny,step=271,241,1/60
        if not (abs(data['x0']-118-step/2)<1e-7 and abs(data['y0']-21.5-step/2)<1e-7):
            raise ValueError('臺灣格網位置錯誤。')
    else:raise ValueError('無此格網。')
    if cfg['signature']!=grid_signature(data):raise ValueError('格網資料版本不符。')
    rows=data['rows']
    if abs(step-data['step'])>1e-9 or len(rows)!=ny or any(len(r)!=nx for r in rows):
        raise ValueError('格網尺寸不符。')
    w,s=data['x0']-step/2,data['y0']-step/2
    return rows,(w,s,w+nx*step,s+ny*step)

def render(cfg,rows,geo,overlay):
    cover=cfg['id']=='COVER21'
    if cfg.get('layers') or cfg['kind']!=('cover' if cover else 'terrain') or cfg['year']!=('2021' if cover else '2022'):
        raise ValueError('圖層、年份或圖種不適用。')
    grid,(w,s,e,n)=grid_for(cfg,rows)
    height,width=len(grid),len(grid[0])
    labels=['< −2000','−2000 至 < 0','0 至 < 200','200 至 < 500','500 至 < 1000','1000 至 < 2000','2000 至 < 4000','≥ 4000']
    bins=COVER if cover else dict(enumerate(zip(labels,TERRAIN_COLORS)))
    counts=dict.fromkeys(bins,0)
    paths={k:[] for k in bins}
    def category(value):
        if cover:
            if value not in COVER:raise ValueError('未識別土地覆蓋類別。')
            return value
        if not -12000<value<9000:raise ValueError('高程缺值或異常。')
        return bisect.bisect_right(HEIGHTS,value)
    ratio=math.cos(math.radians((s+n)/2))
    scale=min(635/(width*ratio),470/height)
    dx,dy=scale*ratio,scale
    pw,ph=dx*width,dy*height
    x0,y0=370-pw/2,338-ph/2
    content=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 738" width="1000" height="738" font-family="sans-serif"><rect width="1000" height="738" fill="white"/>']
    def label(x,y,t,font=16,anchor='start',part='legend'):
        content.append(f'<text x="{x}" y="{y}" font-size="{font}" fill="#143c3a" text-anchor="{anchor}" data-part="{part}">{html.escape(t)}</text>')
    label(35,42,cfg['title']+' · '+cfg['year']+' 年版',24,part='title')
    label(968,42,'北 ↑',18,'end')
    for y,line in enumerate(reversed(grid)):
        start=0
        for code,group in itertools.groupby(line,key=category):
            size=sum(1 for _ in group)
            counts[code]+=size
            # Keep WorldCover hatch patterns in page space, even when enlarged.
            if cover:
                paths[code].append(f'M{start*dx+x0:.3f},{y*dy+y0:.3f}h{size*dx:.3f}v{dy:.3f}h-{size*dx:.3f}Z')
            else:
                paths[code].append(f'M{start},{y}h{size}v1h-{size}Z')
            start+=size
    if cover and counts[0]==width*height:raise ValueError('樣區無有效類別。')
    transform='' if cover else f' transform="translate({x0},{y0}) scale({dx},{dy})"'
    content.append(f'<g shape-rendering="crispEdges"{transform}>')
    for k,line in paths.items():
        if line:content.append(f'<path fill="#{bins[k][1]}" d="{"".join(line)}"/>')
    content.append('</g>')
    content.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" stroke="#233836" fill="none"/>')
    def degree(z,pos,neg):return f'{abs(z):.4f}'.rstrip('0').rstrip('.')+'°'+(pos if z>0 else neg if z<0 else '')
    for x,z,side in [(x0,w,'start'),(x0+pw,e,'end')]:label(x,y0+ph+24,degree(z,'E','W'),15,side,'value')
    for y,z in [(y0,n),(y0+ph,s)]:label(x0+pw/2,y-10 if z==n else y+24,degree(z,'N','S'),15,'middle','value')
    label(725,112,'土地覆蓋' if cover else '高程（公尺）',19)
    label(964,112,'格數',16,'end')
    table=[]
    for k,(name,color) in bins.items():
        if not counts[k] and cover:continue
        y=150+len(table)*(37 if cover else 48)
        content.append(f'<rect data-part="legend" x="725" y="{y-15}" width="17" height="17" fill="#{color}" stroke="#444"/>')
        label(752,y,name,15)
        label(964,y,f'{counts[k]:,}',15,'end','value')
        table.append([name if cover else name+' 公尺',str(counts[k])+' 格'])
    label(35,632,f'{width} × {height} 格 · 經緯網依中緯度調整，非等積投影。格數不代表面積。',15,part='')
    label(35,660,cfg['limit'],14,part='')
    if cover:
        label(35,692,CREDIT,13,part='')
        label(35,716,'ESA WorldCover 2021 v200 · CC BY 4.0 · GeoTeachAI 局部擷取並轉列。',14,part='')
    else:label(35,700,cfg['credit'],15,part='')
    return json.dumps([''.join(content)+'</svg>',cfg['limit']+'格數包含整個矩形視窗，非行政區統計。',table])
