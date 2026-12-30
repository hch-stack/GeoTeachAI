"""WorldCover: aligned WGS84 windows, clipping by center, no imputation."""
import ast,json,math
from collections import Counter
from pathlib import Path
from html import escape
from itertools import groupby
if __package__:from . import explore,zones,fieldwork,grid34
else:import explore,zones,fieldwork,grid34
ROOT=Path(__file__).parent
F=12000
def plan(box,zone=''):
    if zone:
        box=json.loads((ROOT/'zones.json').read_bytes())[zone]
    w,s,e,n=box
    if not (-180<=w<180 and -180<e<=180 and w!=e and -90<=s<n<=90):raise ValueError('請核對經緯度範圍')
    end=e if e>w else e+360
    # Global lattice aligned to WorldCover tiles. Half-open in longitude and latitude.
    stride=next(d for d in range(1,36001) if 36000%d==0 and max(end-w,n-s)*F<=d*320+.00001)
    scale=F/stride
    def edge(x):return math.ceil(x*scale-.5-1e-9)
    L,B,R,T=map(edge,[w,s,end,n])
    if R<=L or T<=B:raise ValueError('範圍過窄，沒有統計格心，請放大範圍')
    points={}
    size=36000//stride
    for j in range(T-1,B-1,-1):
        y=(j+.5)/scale
        for i in range(L,R):
            x=((i+.5)/scale+180)%360-180
            if zone and zones.classify(zone,x,y)!='inside':continue
            points.setdefault((i//size,j//size),[]).append([i-L,T-1-j])
    if not points:raise ValueError('沒有格心落在界內，請改以較小區域查詢')
    if len(points)>64:raise ValueError('範圍超過 64 個圖幅，請分區框選。不可平均各區百分比。')
    tiles=[]
    for (i,j),indices in points.items():
        a=max(L,i*size);b=max(B,j*size);c=min(R,(i+1)*size);d=min(T,(j+1)*size)
        offset=360 if i>=60 else 0
        west=3*i-offset;south=3*j
        code=f'{"N" if south>=0 else "S"}{abs(south):02}{"E" if west>=0 else "W"}{abs(west):03}'
        bbox=','.join(f'{v:.10f}' for v in (a/scale-offset,b/scale,c/scale-offset,d/scale))
        url=(f'https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/{bbox}/{c-a}x{d-b}.npy'
             f'?collection=esa-worldcover&item=ESA_WorldCover_10m_2021_v200_{code}&assets=map&resampling=nearest')
        tiles.append(dict(url=url,width=c-a,height=d-b,left=a-L,top=T-d,indices=indices))
    return dict(zone=zone,box=box,left=L,top=T,width=R-L,height=T-B,stride=stride,tiles=tiles)

def decode(raw,w,h):
    if raw[:8]!=b'\x93NUMPY\x01\x00':raise ValueError('非預期的土地覆蓋格式')
    off=10+int.from_bytes(raw[8:10],'little')
    if off>512 or len(raw)!=off+2*w*h:raise ValueError('格數不符或下載不完整')
    if ast.literal_eval(raw[10:off].decode('ascii'))!={'descr':'|u1','fortran_order':False,'shape':(2,h,w)}:raise ValueError('格網方向或型別不符')
    data,mask=raw[off:off+w*h],raw[off+w*h:]
    if set(mask)-{0,255}:raise ValueError('遮罩異常')
    values=[v if m else 0 for v,m in zip(data,mask)]
    if set(values)-set(grid34.COLORS):raise ValueError('出現未定義的覆蓋類別')
    return values

def compute(p,fetch):
    W,H=p['width'],p['height']
    cells=[[None]*W for _ in range(H)]
    counts=Counter();focus=None
    for t in p['tiles']:
        values=decode(fetch(t['url']),t['width'],t['height'])
        for i,j in t['indices']:
            code=values[(j-t['top'])*t['width']+i-t['left']]
            cells[j][i]=code
            counts[code]+=1
            if code:
                candidate=((i+.5-W/2)**2+(j+.5-H/2)**2,i,j,code)
                if focus is None or candidate<focus:focus=candidate
    if not focus:raise ValueError('界內全部缺值，未計算比例')
    _,i,j,code=focus
    step=p['stride']/F
    x=round(((p['left']+i+.5)*step+180)%360-180,9)
    y=round((p['top']-j-.5)*step,9)
    meta=explore.spec['cover']
    valid=sum(counts.values())-counts[0]
    rows=[dict(code=k,label=meta['classes'][str(k)],count=v,percent=round(100*v/valid,3)) for k,v in counts.most_common() if k]
    method=('原始格網逐格' if p['stride']==1 else f'降解析度抽樣估計（間距 {p["stride"]} 個原始格）')
    area=p['zone'] or '自訂矩形'
    summary=dict(area=area,box=p['box'],method=method,period='2021',valid=valid,missing=counts[0],classes=rows,
      focus=dict(lon=x,lat=y,code=code,label=meta['classes'][str(code)]),step_deg=step,
      limits='WGS84 格心在界內才計，排除界線與缺值。有效格占比不是面積占比。抽樣可能略過小島、狹長地物。中心附近有效格只供查點。',
      boundary=zones.source(p['zone']) if p['zone'] else None,source=[t['url'] for t in p['tiles']],credit=meta['credit'])
    z=min(500/W,450/H)
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 660" width="920" height="660" font-family="sans-serif" fill="#194436"><rect width="920" height="660" fill="#f9faf4"/>',
           f'<text data-part="title" x="24" y="38" font-size="21">2021 土地覆蓋　{escape(area)}　北 ↑</text>',
           f'<text data-part="value" x="24" y="70">{method}　有效 {valid} 格　缺值 {counts[0]} 格</text>',
           f'<text data-part="value" x="24" y="95" font-size="13">西、南、東、北　{", ".join(str(round(v,6)) for v in p["box"])}</text>',
           f'<g shape-rendering="crispEdges" transform="translate({24+(500-W*z)/2} {110+(450-H*z)/2}) scale({z})">']
    for j,line in enumerate(cells):
        col=0
        for k,group in groupby(line):
            length=len(list(group))
            if k is not None:parts.append(f'<rect x="{col}" y="{j}" width="{length}" height="1" fill="{grid34.COLORS[k]}"/>')
            col+=length
    parts.append('</g><text data-part="legend" x="557" y="123">類別　　　　有效格占比</text>')
    for a,r in enumerate(rows):
        yy=159+32*a
        parts.append(f'<rect data-part="legend" x="557" y="{yy-14}" width="17" height="17" fill="{grid34.COLORS[r["code"]]}"/><text data-part="legend" x="585" y="{yy}">{r["label"]}</text><text data-part="value" x="755" y="{yy}">{r["percent"]}%</text>')
    parts.append('<text data-part="legend" x="557" y="535">灰色為缺值，界外留白</text><text x="24" y="594">經緯度示意，格數比例不等同面積比例。單年影像無法推論變化或原因。</text>')
    parts.append(f'<text x="24" y="633" font-size="11">{escape(meta["credit"])}</text></svg>')
    return dict(summary=summary,svg=''.join(parts))

def join(x,y,g,channel,soil,cover):
    z=fieldwork.terrain(g,x,y)
    slope,_=fieldwork.gradient(g,x,y)
    d=fieldwork.river(explore.paths,channel,x,y)
    return dict(lon=x,lat=y,elevation_m=z,slope_deg=slope,river_km=None if d is None else round(d,4),
        river_layer=channel,soil_0_5cm=soil,cover=cover)

def point_from_browser(x,y,soil_doc,soil_url,cover_doc,channel):
    import surface,compare32
    soil=None
    notes=[]
    try:
        r=surface.soil_result(x,y,soil_url,soil_doc)['properties']
        soil=dict(clay_pct=r['clay'][0],sand_pct=r['sand'][0],ph=r['phh2o'][0],soc_gkg=r['soc'][0])
        if all(v is None for v in soil.values()):soil=None
    except (ValueError,KeyError,TypeError,AttributeError):pass
    if soil is None:notes.append('此點未取得表土資料，不以鄰近點填補。')
    url=compare32.cover_url(x,y)
    try:cover=compare32.cover_result(x,y,url,cover_doc)['label']
    except (ValueError,KeyError,TypeError,AttributeError):
        cover=None;notes.append('單點覆蓋未確認，不以區域占比替代。')
    g=fieldwork.detail()
    row=join(x,y,g,channel,soil,cover)
    row.update(notes=notes,source=dict(soil=soil_url,cover=url,river=explore.spec[channel]['source'],terrain=g['urls']),
               credit=['ISRIC SoilGrids CC BY 4.0',explore.spec['cover']['credit'],explore.spec[channel]['credit'],fieldwork.TERRAIN_CREDIT])
    return json.dumps(row,ensure_ascii=False)
