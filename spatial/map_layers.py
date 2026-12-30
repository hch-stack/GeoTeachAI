"""Draw an SVG from the local layers. Uses plate carrée only for display."""
from html import escape
from pathlib import Path
import argparse,math
if __package__:from .analyze import INDEX,load,select,register_grid
else:from analyze import INDEX,load,select,register_grid

def draw(keys,box,title,year=None,card=None,grid=None):
    w,s,e,n=box
    if not -180<=w<e<=180 or not -90<=s<n<=90:raise ValueError('圖面需西小於東、南小於北。跨日界線請分兩張圖。')
    if not keys or len(set(keys))!=len(keys):raise ValueError('請選不重複圖層')
    raster=[k for k in keys if k in ('tw','bd','aus','south')]
    if grid:
        raster.append('region')
        keys=keys+['region']
    if 'cover' in keys:
        if not card:raise ValueError('請以 --card 選土地覆蓋樣區，例如 TC')
        grid=next((g for g in load('cover') if g['card']==card),None)
        if not grid:raise ValueError('找不到土地覆蓋樣區')
        raster.append('cover')
    if len(raster)>1:raise ValueError('每張圖選一份地形')
    if year is not None and not {'quakes','volcano'}.intersection(keys):raise ValueError('年份僅供地震、火山使用')
    scale=min(1000/(e-w),620/(n-s))
    width,height=(e-w)*scale,(n-s)*scale
    if grid and grid.get("wraps") and w<0<e:raise ValueError("換日線格網請分東西兩圖")
    x=lambda a:40+scale*(a-w)
    y=lambda a:85+scale*(n-a)
    body=[];notes=[]
    def text(a,b,t,size=16,color='#163d3b',part=''):
        return f'<text data-part="{part}" x="{a}" y="{b}" font-size="{size}" fill="{color}">{escape(t)}</text>'
    if raster:
        k=raster[0];g=grid or load(k);step=g['step'];r=step*scale
        bins=[-1e6,0,20,200,1000,2000];colors=['#cce4f1','#deefd5','#a8cf9b','#f3e4ad','#d49a61','#966748']
        if k=='cover':
            if (e-w)>1 or (n-s)>1:raise ValueError('請先以 --bbox 放大至樣區附近（一度內）')
            bins=list(map(int,INDEX[k]['classes']))
            colors=['#006400','#ffbb22','#ffec79','#f392c9','#b92e35','#b4b4b4','#eefaff','#0064c8','#0096a0','#00cf75','#fae6a0']
        def gx(i):
            a=g['x0']+step*i
            return x(a-360 if g.get('wraps') and e<=0 else a)
        any_cell=False
        for j,row in enumerate(g['rows']):
            py=y(g['y0']+step*j)-r/2
            if py+r<85 or py>85+height:continue
            last=None
            for i,v in enumerate(row+[None]):
                c=None if v is None or (k=="cover" and v==0) else max(t for t,b in enumerate(bins) if v>=b)
                if last!=c:
                    if last is not None:
                        px=gx(start)-r/2
                        if px+(i-start)*r>=40 and px<=40+width:
                            body.append(f'<rect x="{px:.3f}" y="{py:.3f}" width="{(i-start)*r+.02:.3f}" height="{r+.02:.3f}" fill="{colors[last]}"/>')
                            any_cell=True
                    last,start=c,i
        if not any_cell:raise ValueError('地形格網超出範圍')
        for col,label in zip(colors,INDEX[k]['classes'].values() if k=='cover' else ['負高程','0–<20','20–<200','200–<1000','1000–<2000','≥2000']):
            notes.append((col,label if k=='cover' else label+' m'))
    palette={'ice':'#60b6df','coasts':'#748d8b','plates':'#80439b','rivers':'#2161a0','lakes':'#508fbc','basins':'#236354',
             'soil':'#573525','geology':'#954490','volcano':'#d94213','climate':'#cc4819','ocean':'#006987','quakes':'#c4233a','profiles':'#785311'}
    for k in palette:
        if k not in keys:continue
        color=palette[k];label=INDEX[k]['title']
        if k in ('coasts','plates','rivers','lakes','basins','ice'):
            for f in load(k)['features']:
                geom=f['geometry']
                parts=[geom['coordinates']] if geom['type']=='LineString' else geom['coordinates']
                lines=[]
                for coords in parts:
                    xx,yy=zip(*coords)
                    if max(xx)<w or min(xx)>e or max(yy)<s or min(yy)>n:continue
                    prev=None
                    for a,b in coords:
                        op='M' if prev is None or abs(prev-a)>180 else 'L'
                        lines.append(f'{op}{x(a):.2f},{y(b):.2f}')
                        prev=a
                if lines:
                    fill=color if k in ('ice','lakes') else 'none'
                    body.append(f'<path stroke="{color}" stroke-width="1.2" fill="{fill}" fill-rule="evenodd" d="{"".join(lines)}"/>')
        else:
            points=list(select(k,[],box,year if k in ('quakes','volcano') else None,card if k in ('soil','profiles','ocean','climate') and 'cover' not in keys else None))
            if not points:raise ValueError('選取範圍無樣點 '+k)
            label+=f' · {len(points)} 筆'
            if k=='volcano':label+=f' · {year or "1900–2024"}'
            if k=='quakes':label+=f' · {year or "2020–2024"} UTC'
            for p in points:
                tip=escape(str(p.get('name') or p.get('id') or p['card']))
                body.append(f'<circle cx="{x(p["lon"]):.2f}" cy="{y(p["lat"]):.2f}" r="3.6" fill="{color}" stroke="white" stroke-width=".7"><title>{tip}</title></circle>')
        notes.append((color,label))
    H=180+height+26*math.ceil(len(notes)/2)+21*len(keys)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{math.ceil(H)}" font-family="sans-serif"><rect width="100%" height="100%" fill="#fff"/>'+text(40,38,title,26,part='title')
    svg+=text(40,67,f'經度 {w:.9g} 至 {e:.9g}°　緯度 {s:.9g} 至 {n:.9g}°　北向上 · 等距圓柱示意 · 空白不表示零 · 不以圖面量距',15,part='value')
    svg+=f'<defs><clipPath id="frame"><rect x="40" y="85" width="{width}" height="{height}"/></clipPath></defs><g clip-path="url(#frame)"><rect width="100%" height="100%" fill="#f3f6f5"/>'+''.join(body)+'</g>'
    for i,(color,label) in enumerate(notes):
        bx,by=40+i%2*510,116+height+i//2*26
        svg+=f'<rect data-part="legend" x="{bx}" y="{by-14}" width="16" height="16" fill="{color}"/>'+text(bx+24,by,label,part='legend')
    offset=140+height+26*math.ceil(len(notes)/2)
    for i,k in enumerate(keys):
        credit={'region':'NOAA NCEI ETOPO 2022','volcano':'NOAA NCEI Significant Volcanic Eruptions','geology':'Macrostrat CC BY 4.0','soil':'ISRIC SoilGrids CC BY 4.0','cover':'© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium','tw':'NOAA ETOPO 2022','bd':'NOAA ETOPO 2022','south':'NOAA ETOPO 2022','aus':'NOAA ETOPO 2022','profiles':'NOAA ETOPO1 2009','climate':'NASA POWER / MERRA-2 2001–2025 CC BY 4.0','plates':'Peter Bird 2003 / Hugo Ahlenius, Nordpil via fraxen · ODC-By 1.0','quakes':'USGS ComCat','basins':'水利署 河川流域範圍圖 · 政府資料開放授權條款第 1 版','ocean':'NOAA Global Drifter Program / AOML · CC BY 4.0'}
        svg+=text(40,offset+i*21,k+' · '+credit.get(k,'Natural Earth')+' · '+INDEX[k]['period'],13)
    return svg+text(40,H-13,'GeoTeachAI · HgeoH   |   處理、原始網址與完整署名請隨圖附上 layers.json。',13)+'</svg>'

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('layers',nargs='+',choices=list(INDEX))
    parser.add_argument('--bbox',nargs=4,type=float,default=(-180,-90,180,90))
    parser.add_argument('--grid')
    parser.add_argument('--year',type=int)
    parser.add_argument('--card')
    parser.add_argument('--title',default='地理圖層比較')
    parser.add_argument('--output',type=Path,help='同時輸出彩色與黑白 SVG')
    args=parser.parse_args()
    grid=register_grid(args.grid) if args.grid else None
    image=draw(args.layers,args.bbox,args.title,args.year,args.card,grid)
    if args.output:
        if args.output.suffix.lower()!='.svg':parser.error('輸出檔名須以 .svg 結尾')
        import sys
        if not Path(__file__).with_name('print_svg.py').exists():
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from print_svg import print_svg
        mono=print_svg(image)
        args.output.write_text(image,encoding='utf-8')
        args.output.with_name(args.output.stem+'-黑白.svg').write_text(mono,encoding='utf-8')
    else:
        print(image)
