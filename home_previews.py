import json, math, xml.etree.ElementTree as ET
from pathlib import Path

def publish():
    def data(s):return json.loads(Path(s+'.json').read_text())
    def svg(v,body):return f'<svg viewBox="{v}" xmlns="http://www.w3.org/2000/svg">{body}</svg>'
    pal=dict(zip('#084758 #167d82 #4cb9ab #9bdcca #e2f4ec'.split(),'#115447 #308974 #72b696 #b2d59c #e1eec9'.split()))
    m1=svg('0 40 900 480',''.join(f'<path d="{x.get("d")}" fill="{pal[x.get("fill")]}" stroke="#fafbfa" stroke-width="2"/>' for x in ET.parse('C49.svg').iter('{http://www.w3.org/2000/svg}path')))
    v=data('api/CL16')
    l='<g stroke="#d0dee1">'+''.join(f'<path d="M30 {y}H330"/>' for y in [29,73,117])+'</g>'
    for name,clr in [('華沙','#d48447'),('倫敦','#327d9a')]:
     pts=[(30+27*i,117-float(r[4])*4.4) for i,r in enumerate(r for r in v if r[0]==name)]
     l+=f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" stroke="{clr}" fill="none" stroke-width="3" stroke-linejoin="round"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{clr}"/>' for x,y in pts)
    l+='<g font-size="11" fill="#516c77">'+''.join(f'<text x="{30+i*27}" y="156" text-anchor="middle">{i+1}月</text>' for i in [0,2,4,6,8,11])+'''<text x="4" y="14">°C</text><text x="6" y="33">20</text><text x="6" y="77">10</text><text x="12" y="121">0</text><text x="43" y="23" fill="#327d9a">● 倫敦</text><text x="43" y="40" fill="#c06a32">● 華沙</text></g>'''
    m2=svg('0 0 360 165',l)
    m1=m1.replace('</svg>','<g font-size="34" fill="#345646"><text x="550" y="405">高齡人口比例</text><text x="550" y="451">低</text>'+''.join(f'<rect x="{598+i*39}" y="426" width="38" height="25" fill="{c}"/>' for i,c in enumerate(reversed(list(pal.values()))))+'<text x="805" y="451">高</text></g></svg>')
    county=data('geo/county')
    values={r[1]:float(r[3]) for r in data('api/FARMRICEC')}
    # Round projected coordinates only for the small county thumbnail.
    def ring(path):
        points = []
        for x,y in path:
            point = f'{round(x/1000)},{round(y/1000)}'
            if not points or points[-1]!=point:
                points.append(point)
        return 'M'+' '.join(points)+'Z' if len(points)>=3 else ''
    m3=svg('-65 -2910 600 550',''.join('<path d="'+''.join(ring(path) for path in paths)+'" fill="#d5dfbe" stroke="#ffffff" stroke-width="1.55"/>' for code,name,xy,paths in county)+''.join(f'<circle cx="{x/1000}" cy="{y/1000}" r="{math.sqrt(values[code])*.00174}" fill="#da852c" fill-opacity=".73" stroke="#b76b1e" stroke-width="1.55"/>'for code,name,(x,y),_ in county if code in values))
    m3=m3.replace('</svg>','<g font-size="32" fill="#795021"><text x="379" y="-2655">產量</text><circle cx="402" cy="-2595" r="28.5" fill="#d69343"/><circle cx="402" cy="-2515" r="10.6" fill="#d69343"/><text x="445" y="-2583">多</text><text x="445" y="-2503">少</text></g></svg>')
    for key,svg_text in [('C49',m1),('CL16',m2),('FARMRICEC',m3)]:
     Path(f'preview-{key}.svg').write_text(svg_text)
