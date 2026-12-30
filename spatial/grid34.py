"""Small, north-up categorical windows. Do not estimate area by cell counts."""
import json,math,ast
from collections import Counter
from itertools import groupby
if __package__:from . import analyze
else:import analyze
COLORS={10:'#09613e',20:'#af7844',30:'#c1cf62',40:'#efb434',50:'#bd4356',60:'#a9a5a0',70:'#c4ebf0',80:'#236fa2',90:'#37a6a2',95:'#724990',100:'#f0cca0',0:'#e5e8e3'}
def window(x,y,n):
    if not (-180<=x<180 and -90<y<90 and n in (60,120)):raise ValueError('請核對範圍')
    w,s=math.floor(x/3)*3,math.floor(y/3)*3
    tile=f'{"N" if s>=0 else "S"}{abs(s):02}{"E" if w>=0 else "W"}{abs(w):03}'
    i,j=round(x*12000),round(y*12000)
    bbox=[(i-n//2)/12000,(j-n//2)/12000,(i+n//2)/12000,(j+n//2)/12000]
    if bbox[0]<w or bbox[1]<s or bbox[2]>w+3 or bbox[3]>s+3:raise ValueError('跨越三度圖幅，請移動中心或縮小範圍')
    box=','.join(f'{a:.10f}' for a in bbox)
    url=(f'https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/{box}/{n}x{n}.npy'
         f'?collection=esa-worldcover&item=ESA_WorldCover_10m_2021_v200_{tile}&assets=map&resampling=nearest')
    return dict(url=url,bbox=bbox,n=n,center=[x,y])
def render(x,y,n,raw):
    info=window(x,y,n)
    if raw[:8]!=b'\x93NUMPY\x01\x00':raise ValueError('格式異常')
    off=10+int.from_bytes(raw[8:10],'little')
    if off>512 or len(raw)!=off+2*n*n:raise ValueError('格網不完整')
    if ast.literal_eval(raw[10:off].decode('ascii'))!={'descr':'|u1','fortran_order':False,'shape':(2,n,n)}:raise ValueError('格網格式異常')
    data,mask=raw[off:off+n*n],raw[off+n*n:]
    if set(mask)-{0,255}:raise ValueError('遮罩異常')
    cells=[v if m else 0 for v,m in zip(data,mask)]
    counts=Counter(cells)
    valid=n*n-counts[0]
    if not valid or set(counts)-set(COLORS):raise ValueError('無可用資料或未知類別')
    meta=analyze.INDEX['cover']
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="652" viewBox="0 0 880 652" font-family="sans-serif" fill="#153d35"><rect width="100%" height="100%" fill="#fafbf6"/>',
           f'<text data-part="title" x="28" y="39" font-size="23">2021 土地覆蓋　{x}°, {y}°　｜　北 ↑</text>',
           f'<text data-part="value" x="28" y="68" font-size="16">{n} × {n} 格　有效 {valid} 格　缺值 {counts[0]} 格　經緯度格網示意</text>',
           f'<g transform="translate(28,92) scale({480/n})" shape-rendering="crispEdges">']
    for row in range(n):
        col=0
        for code,g in groupby(cells[row*n:row*n+n]):
            length=len(list(g))
            parts.append(f'<rect x="{col}" y="{row}" width="{length}" height="1" fill="{COLORS[code]}"/>')
            col+=length
    parts.append('</g><text data-part="legend" x="544" y="113" font-size="18">類別　　格數　　有效格占比</text>')
    rows=[]
    for i,(code,num) in enumerate(counts.most_common()):
        label=meta['classes'].get(str(code),'缺值')
        pct=round(num*100/valid,2) if code else None
        rows.append(dict(code=code,label=label,count=num,percent=pct))
        yy=143+34*i
        parts.append(f'<rect data-part="legend" x="544" y="{yy-14}" width="16" height="16" fill="{COLORS[code]}"/><text data-part="legend" x="570" y="{yy}">{label}<tspan data-part="value">　{num}　{str(pct)+"%" if pct is not None else "—"}</tspan></text>')
    parts.append('<text x="28" y="599" font-size="15">色塊代表地表覆蓋。比例僅以有效格數計，不等同實際面積比例或土地用途。</text>')
    parts.append(f'<text x="28" y="632" font-size="11">{meta["credit"]}</text></svg>')
    return dict(**info,valid=valid,missing=counts[0],classes=rows,credit=meta['credit'],svg=''.join(parts))
