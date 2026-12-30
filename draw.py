"""GeoTeachAI. Save this file beside the reviewed chart.py. Python 3.9+."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

BASE='https://hch-stack.github.io/GeoTeachAI/'


"""Monochrome companion for trusted SVG emitted by GeoTeachAI's Python renderers."""
def print_svg(svg):
    import re
    if not svg.startswith('<svg') or not svg.endswith('</svg>'):
        raise ValueError('缺少完整的圖表')
    patterns={}
    def tone(n):
        return '#'+('%02x'%n)*3
    def pattern(kind,bg=255,ink=35):
        key=f'gt-{kind}-{bg}-{ink}'
        lines={'up':'M-1 1L1 -1M0 8L8 0M7 9L9 7','down':'M-1 7L1 9M0 0L8 8M7 -1L9 1',
               'grid':'M0 4H8M4 0V8','bars':'M0 4H8','vertical':'M4 0V8',
               'cross':'M0 0L8 8M0 8L8 0'}
        mark=(f'<path d="{lines[kind]}" stroke="{tone(ink)}" stroke-width="1.2"/>' if kind in lines
              else f'<circle cx="4" cy="4" r="1.65" fill="{tone(ink)}"/>')
        patterns[key]=f'<pattern id="{key}" patternUnits="userSpaceOnUse" width="8" height="8"><rect width="8" height="8" fill="{tone(bg)}"/>{mark}</pattern>'
        return f'url(#{key})'
    fills={}
    def scale(colors,levels):
        fills.update(zip(colors.split(),map(tone,levels)))
    for ramp in ('e2f4ee 9edccd 53baae 1c8387 084b5e','e2f4ec 9bdcca 4cb9ab 167d82 084758'):
        scale(ramp,[242,192,145,94,41])
    scale('cce4f1 deefd5 a8cf9b f3e4ad d49a61 966748',[235,202,159,117,75,34])
    scale('a5cce0 e3f0f3 eef3d7 bed6a3 95ba89 e6c386 ac7956 e9dcce',[244,217,187,156,124,92,60,30])
    scale('479ba4 98cecc 1b797c e79b50 126858 a75220 e87839 c75423 086889 ce401d',[176,185,50,168,50,170,30,20,220,20])
    for c in ['dadfe0','d7dddd','e5e8e3']:
        fills[c]=pattern('up')
    fills.update({'914609':pattern('down',60,255),'edb461':pattern('down',196,20),
                  'f7f5ed':'#fff','78c7cd':'#aaa','14537b':'#222'})
    cover=[tone(45),pattern('vertical'),tone(185),pattern('bars'),pattern('grid',115,255),
           tone(130),tone(245),tone(85),pattern('dots'),pattern('cross'),pattern('dots',80,255)]
    for palette in ('09613e af7844 c1cf62 efb434 bd4356 a9a5a0 c4ebf0 236fa2 37a6a2 724990 f0cca0',
                    '006400 ffbb22 ffec79 f392c9 b92e35 b4b4b4 eeFAff 0064c8 0096a0 00cf75 fae6a0'):
        fills.update(zip(palette.lower().split(),cover))
    contours='123963 1a72ac 4aaed4 182e2e 589b55 a89c24 d47d28 af491e 8c2743 49133b'.split()
    lines={'ad421a':'9 5','12587a':'9 5','80439b':'8 3','733b96':'8 3','aa2764':'8 3',
           '236354':'2 3','283c82':'6 4','858585':'2 4','1759ae':'3 2'}
    gray={'8b9f9b':150,'748d8b':150,'32474c':135,'2161a0':60,'366cce':60,'1759ae':75,'858585':110}
    series='117364 bf571c 4d56a0 8f376a 755426 386a92'.split()
    marks='b93615 601775 044139 172283 853719 255ea3 612854 343b33'.split()
    markers='573525 954490 d94213 cc4819 006987 c4233a 785311'.split()
    def fallback(c):
        if c in ('white','fff'):return '#fff'
        if c in ('black','000'):return '#000'
        if len(c)==3:c=''.join(x*2 for x in c)
        v=round(sum(int(c[i:i+2],16)*w for i,w in [(0,.299),(2,.587),(4,.114)]))
        return tone(255 if v>=235 else max(20,v-28))
    def contour_path(d):
        # Join contiguous triangle segments so dashes do not restart at every cell.
        edges={}
        for x,y in re.findall(r'M([.0-9,-]+)L([.0-9,-]+)',d):
            if x==y:continue
            edges.setdefault(x,set()).add(y)
            edges.setdefault(y,set()).add(x)
        chunks=[]
        for origin in sorted(edges,key=lambda x:(len(edges[x])!=1,x)):
            while edges[origin]:
                p=origin
                chunks.append('M'+p)
                while edges[p]:
                    q=min(edges[p])
                    edges[p].remove(q)
                    edges[q].remove(p)
                    chunks.append('L'+q)
                    p=q
        return ''.join(chunks)+d[d.rindex('M816,'):]
    def recolor(m):
        tag,attrs=m[1],m[2]
        if tag in ('text','svg','g'):
            attrs=re.sub(r' fill="(?!none)[^"]+"',' fill="#111"',attrs)
            return '<'+tag+attrs+'>'
        colors={k:v.lstrip('#').lower() for k,v in re.findall(r' (fill|stroke)="(#[a-fA-F0-9]+|white|black)"',attrs)}
        f,s=colors.get('fill'),colors.get('stroke')
        def attr(k,v):
            nonlocal attrs
            token=' '+k+'="'
            if token in attrs:attrs=re.sub(token+'[^"]*"',token+str(v)+'"',attrs)
            else:attrs=token+str(v)+'"'+attrs
        if f:
            attr('fill',fills.get(f) or fallback(f))
            if tag=='rect' and f in ('f7f5ed','e2f4ee','e2f4ec','eefaff','c4ebf0') and re.search(r' width="(16|17|19|22)"',attrs) and re.search(r' height="(16|17|19|22)"',attrs):
                attr('stroke','#555')
                attr('stroke-width','.6')
            if f in ('086889','ce401d'):
                attr('stroke','#111' if f=='086889' else '#fff')
                attr('stroke-width','1')
            if f in series and tag=='rect':
                attr('stroke-dasharray',['30 1','9 4','2 3','9 3 2 3','12 5','3 3'][series.index(f)])
            if f in marks+markers and tag in ('circle','rect'):
                i=(marks if f in marks else markers).index(f)
                a=dict(re.findall(r' (\w+)="([^"]+)"',attrs))
                x,y=(a['cx'],a['cy']) if tag=='circle' else (float(a['x'])+8,float(a['y'])+8)
                r=float(a.get('r',6))
                shape=['M-1 0A1 1 0 1 0 1 0A1 1 0 1 0 -1 0Z','M0 -1.2L1 1H-1Z','M-1 -1H1V1H-1Z','M0 -1.2L1 0L0 1.2L-1 0Z'][i%4]
                key = ' data-part="legend"' if 'data-part="legend"' in attrs else ''
                return f'<path transform="translate({x} {y}) scale({r})"{key} d="{shape}" fill="{("#111" if i<4 else "#fff")}" stroke="#111" stroke-width=".28"'+('/>' if attrs.endswith('/') else '>')
            if f in gray or f in ('aa0751','2161a0','366cce','80439b','733b96','aa2764','236354','283c82'):
                attr('fill',tone(gray.get(f,20)))
                if f in lines or f=='aa0751':
                    attr('fill','none')
                    attr('stroke',tone(gray.get(f,20)))
                    attr('stroke-width','2')
                    if f in lines:attr('stroke-dasharray',lines[f])
        if s and f not in ('086889','ce401d'):
            attr('stroke',tone(gray[s]) if s in gray else fallback(s))
            if s in lines:attr('stroke-dasharray',lines[s])
            if s in ('52787b','537674','59817f','486b76'):
                attr('stroke','#444')
                if 'stroke-width=".45"' in attrs:attr('stroke-width','.62')
            if s in contours and 'M816,' in attrs:
                i=contours.index(s)
                attr('stroke','#111' if i<5 else '#666')
                attr('stroke-width','1.35' if i<5 else '2.25')
                if i%5:
                    attr('stroke-dasharray',['','8 4','2 3','10 3 2 3','4 3'][i%5])
                    attr('d',contour_path(re.search(r' d="([^"]+)"',attrs)[1]))
        return '<'+tag+attrs+'>'
    # Preserve titles, labels and source text. Only change legends written by the renderer.
    def convert(m):
        result=recolor(m)
        if result.startswith('<path transform=') and m[1]=='circle' and m[3]:
            return result+m[3].replace('</circle>','</path>')
        return result+(m[3] or '')
    # Link each bounding rectangle to its legend even without the series colours.
    for i,c in enumerate(series):
        if f'fill="#{c}" fill-opacity=".12"' not in svg:continue
        svg=re.sub(r'(<text [^>]*fill="#'+c+r'">)',lambda m:m[1]+str(i+1)+' · ',svg)
        def number(m):
            x,y=float(m[1]),float(m[2])
            return m[0]+f'<text x="{x+3}" y="{y+16}" font-size="14">{i+1}</text>'
        svg=re.sub(r'<rect x="([^"]+)" y="([^"]+)" [^>]*fill="#'+c+r'" fill-opacity=".12"[^>]*><title>[^<]*</title></rect>',number,svg)
    out=re.sub(r'<(svg|text|g|path|polyline|polygon|circle|rect|line)\b([^>]*?)>((?:<title>[^<]*</title>)?</circle>)?',convert,svg)
    for old,new in [('灰色缺值','斜線缺值'),('灰色為缺值，界外留白','斜線為缺值，界外留白'),
                    ('灰色為缺資料，淡綠為有資料。','斜線為缺資料，淺灰為有資料。'),
                    ('圓面積與數值成正比，灰色未列，淡綠無圓為零。','圓面積與數值成正比，斜線未列，淺灰無圓為零。'),
                    ('登記總數之差，非比率。橙色為負，藍色為正，米白為零。','登記總數之差，非比率。反斜線為負，灰階為正，白色為零。'),
                    ('紅圈 · 河流環域內','實線圈 · 河流環域內'),('藍圈 · 環域外','虛線圈 · 環域外'),('灰圈 · ','點線圈 · ')]:
        out=out.replace('>'+old,'>'+new)
    defs=''.join(v for k,v in patterns.items() if 'url(#'+k+')' in out)
    return out.replace('>','><defs>'+defs+'</defs>',1) if defs else out

def verify(data,digest):
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('版本不同或內容不完整，請更新 draw.py 和 chart.py。')
    return data


def fetch(path,digest):
    with urlopen(BASE+path,timeout=30) as response:
        return json.loads(verify(response.read(),digest))


def draw(key,number=None):
    if not __debug__:raise ValueError('請用一般模式執行。')
    bucket=hashlib.sha256(key.encode()).digest()[0]%16
    files=fetch(f'lite/files-{bucket}.json',['cdc3fb6b440873c24269f4e61658eb87e25889ee0ac03279a3d77089616f11e3', '538581c32c17c52f37f3d8e1ccb7362d69ef2f651fa8251fd36af16dd3518476', 'c4bf24e8678b4699435ec1bbc5eba5af9f9316d7de27df6f29dc9a9417b1b521', '3926aeba7865f737e647b60365ccd58d1fcbd7b23389ca4bc3c4e291c9f75202', 'b1a517e3f77f11aa23dcb88b6a747efee13cf8171c91aba0da05c1c3f6cf8c88', '17a73027d6a5a28812e3ee95af13bb603d257203fe5769ad7c0a54cf28d9f0c2', '871ac280ce9728239cbd90317d8301de149b764eb38d45c42af23d044d89121b', '3a20c7e9817cc67cf14f1eee0bfa474e9100ee672a44aedbcf7171cb86bd073c', '095b74281c1e2a80d95e259276d44a4d9c3b499540fa4dd8f8a4103c9fe38cc5', '46f4be00fb103e95685e9463cab4eea781df9657f0f706a22385b9c8886693e2', '95c43fe8ed079980cf1ef395b9cf8458a5b323e1880844a18fbf5e9bd2c8402c', 'b4fef799fc8e13e4595d09ff79ba85942025e053d44e3a2792f4c12b1f4c0999', 'f2a7a1db74ca462caf7cb9e981e762a9ef32df095ade50a14a974c3434b9eaad', '77d2ad37a484382f945291e69f0455777d42dc72d3178dd482f597af2257856a', '3d348cd8121a5cfa6e475b5cdfff33947093fc7986d3694e164b4a225646113b', '46f4593a6af21ef41a548917604c85e6ee7cea81df9fb42fd55538be2f674c05'][bucket])
    if 'api/'+key+'-links.json' not in files:raise ValueError('查無卡號。')
    def get(path):return fetch(path,files[path])
    routes=get('api/'+key+'-links.json')
    if number is None:
        for i,r in enumerate(routes,1):print(i,r['title'],r['url'])
        return
    if not 1<=number<=len(routes):raise ValueError('沒有此圖號。')
    r=routes[number-1]
    print(r['url'])
    verify(Path(__file__).with_name('chart.py').read_bytes(),files['chart.py'])
    import chart
    if key=='R3901':
        for url in get('api/ready/R3901.json')['source']:
            try:
                with urlopen(url,timeout=18) as response:
                    svg,note,*_=json.loads(chart.render(r,response.read().decode(),{}))
                print(r['credit'],note,url)
                return svg
            except (OSError,ValueError,KeyError,IndexError,TypeError,AssertionError):
                continue
        raise ValueError('無法確認普查資料版本，停止製圖。')
    geo=r['geo']
    shapes=get('districts.json' if geo=='districts' else 'geo/'+geo+'.json') if geo else {}
    svg,note,*_=json.loads(chart.render(r,'',shapes,get('api/'+key+'.json')))
    print(r['credit'],note,BASE+'lite/'+key+'.txt',sep='\n')
    return svg


if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('python draw.py C49 1')
    args=sys.argv[1:]
    drawing=draw(args[0],int(args[1]) if len(args)==2 else None)
    if drawing:
        stem=args[0]+'-'+str(int(args[1]))
        Path(stem+'.svg').write_text(drawing,encoding='utf-8')
        Path(stem+'-黑白.svg').write_text(print_svg(drawing),encoding='utf-8')
