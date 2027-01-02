"""NOAA GDP sampled climatology, no interpolation. Run from repository root."""
import csv,json,math
from pathlib import Path
from statistics import mean
from fetch import areas,query
D=Path(__file__).parent
data={}
for k in areas:
    rows=(D/(k+'.txt')).read_text().splitlines()
    assert rows[1].endswith('degrees_east,degrees_north,meters per second,meters per second')
    for line in rows[2:]:
        row=list(map(float,line.split(',')))
        x,y,u,v=row[-4:]
        if math.isfinite(u) and math.isfinite(v):
            data.setdefault((k,int(row[0])+1 if len(row)==5 else 0),[]).append((x,y,u,v))
land=json.loads(Path('workshop/world.json').read_bytes())['paths']['land']
rings=[]
for r in land.split('M')[1:]:
    pts=[tuple(map(float,p.split(','))) for p in r.split()]
    rings.append((r,[(x*.36-180,90-y*.36) for x,y in pts]))
sets=[
 ('cold','親潮與拉布拉多涼流｜中高緯海域年平均流向',
 [('oyashio',0,'北海道東方・親潮海域',148.125,44.125),('labrador',0,'加拿大東岸・拉布拉多涼流海域',-53.875,53.125)],
 '圈選兩處偏南的流向。鄰近格點可能屬其他流系，寒暖性質不能單憑流向判定。'),
 ('counterflow','太平洋北赤道逆流｜東西向流速的緯度差異',
 [('counter',0,'中、東太平洋低緯海域',-142.875,7.125)],
 '各緯列取圖內 26 個格點的東向分量算術平均，不代表整個太平洋。正值向東、負值向西。'),
 ('monsoon','北印度洋季風洋流｜一月與七月',
 [('monsoon',1,'一月・東北季風期',80.625,5.125),('monsoon',7,'七月・西南季風期',80.625,5.125)],
 '比較斯里蘭卡南方同一格點的東向分量。流向有季節差異，並非整個海域同步反轉。')]
def txt(x,y,s,size=18,anchor='start',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" {extra}>{s}</text>'
def draw(key,title,panels,note,mode):
    full=mode in ('','-bw')
    blank=mode=='-blank'
    bw=mode!=''
    ink='#202020' if bw else '#162f40'
    start='#333' if bw else '#006576'
    end='#111' if bw else '#b44820'
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 920" width="1440" height="920" fill="{ink}" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif"><rect width="1440" height="920" fill="white"/>',
       txt(48,62,title if full else '海洋表層流向｜'+('空白底圖' if blank else '讀圖練習'),33,extra='font-weight="700"'),
       txt(1390,60,'GeoTeachAI    /    全球洋流',20,'end'),
       txt(48,105,'等經緯度投影　｜　箭頭依東、北向分量表示羅盤方向，等長不代表等速。無資料處不畫，流速小於 0.05 m/s 以點表示。' if not blank else '等經緯度投影　｜　經緯線單位為度。')]
    for i,(k,m,label,cx,cy) in enumerate(panels):
        pts=data[k,m]
        west,east,south,north,_=areas[k]
        w=920 if k=='counter' else 610
        scale=w/(east-west+2)
        h=scale*(north-south+2)
        left=75+i*695
        top=425-h/2
        def xy(x,y):return left+(x-west+1)*scale,top+(north+1-y)*scale
        a.append(txt(left,163,label if full else ('一月' if m==1 else '七月' if m==7 else '海域 '+str(i+1)),23,extra='font-weight="bold"'))
        bg='#fff' if bw else '#f3f9fb'
        a.append(f'<rect x="{left}" y="{top}" width="{w}" height="{h}" fill="{bg}" stroke="#888"/>')
        paths=''.join('M'+r+'Z' for r,ls in rings if any(west-3<x<east+3 and south-3<y<north+3 for x,y in ls))
        tx,ty=xy(-180,90)
        if paths:
            a.append(f'<clipPath id="c{i}"><rect x="{left}" y="{top}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#c{i})"><path transform="translate({tx} {ty}) scale({scale*.36})" fill="{"#ddd" if bw else "#d6e0d5"}" stroke="#777" stroke-width="{.85/(scale*.36)}" d="{paths}"/></g>')
        for x in range(west,east+1):
            if x% (5 if k in ("oyashio","labrador") else 10):continue
            X=xy(x,0)[0]
            a.extend([f'<path d="M{X} {top}v{h}" stroke="#bbb" stroke-dasharray="3 5"/>',txt(X,top+h+25,str(abs(x))+'°'+('E' if x>0 else 'W'),16,'middle')])
        for y in range(south,north+1):
            if y%5:continue
            Y=xy(0,y)[1]
            a.extend([f'<path d="M{left} {Y}h{w}" stroke="#aaa" stroke-dasharray="{"3 5" if y else "9 3"}"/>',txt(left-7,Y+6,str(abs(y))+'°'+('N' if y>0 else 'S' if y<0 else ''),16,'end')])
        if blank:continue
        for x,y,u,v in pts:
            X,Y=xy(x,y)
            if math.hypot(u,v)<.05:
                a.append(f'<circle cx="{X}" cy="{Y}" r="1.9"/>')
            else:
                a.append(f'<path transform="translate({X} {Y}) rotate({math.degrees(math.atan2(-v,u)):.2f}) scale({.88 if k in ("oyashio","labrador") else 1.2})" d="M-8 0H8L2 -4M8 0L2 4" stroke="{start}" stroke-width="2" fill="none"/>')
            if full and (x,y)==(cx,cy):
                a.append(f'<circle cx="{X}" cy="{Y}" r="11" fill="none" stroke="{end}" stroke-width="2.5"/>')
                a.append(txt(left,734,f'◎ {abs(x)}°{"W" if x<0 else "E"}、{y}°N　東向 {u:+.2f}　北向 {v:+.2f} m/s',19,extra=f'fill="{end}"'))
        if k=='counter':
            a.append(txt(1060,163,'緯列平均東向分量（m/s）',21))
            for j,y in enumerate(sorted({p[1] for p in pts},reverse=True)):
                us=[u for _,b,u,v in pts if b==y]
                assert len(us)==26
                s=mean(us)
                y0=xy(0,y)[1]
                a.extend([txt(1050,y0+6,f'{abs(y):g}°'+('N' if y>0 else 'S'),16),f'<rect x="{1230+min(s*230,0)}" y="{y0-10}" width="{abs(s*230)}" height="20" fill="{start if s<0 else end}"/>',txt(1345,y0+6,f'{s:+.2f}',17)])
            a.append('<path d="M1230 218V632" stroke="#555"/>')
            a.append(txt(1230,690,'← 西　　0　　東 →',17,'middle'))
    a+= [txt(48,788,note if full else '氣候平均資料截至 2023-02-28，起年未列，不代表即時海況。',20),
          txt(48,836,'NOAA Global Drifter Program  ·  CC BY 4.0　｜　Natural Earth 1:50m　｜　GeoTeachAI 抽樣重繪',18),
          txt(48,873,'來源格距 0.25°。圖中僅顯示抽樣格點，資料截至 2023-02-28，起年未列。海流名稱為區域判讀，箭頭不表示實際漂移路徑。',17),'</svg>']
    return ''.join(a)
items=[]
for key,title,panels,note in sets:
    for suffix in ('','-bw','-practice','-blank'):
        (D/(key+suffix+'.svg')).write_text(draw(key,title,panels,note,suffix))
    with (D/(key+'.csv')).open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['region','period','longitude','latitude','east_m_s','north_m_s','highlight'])
        for k,m,_,cx,cy in panels:
            for x,y,u,v in data[k,m]:
                w.writerow([k,m or 'annual',x,y,u,v,int((x,y)==(cx,cy))])
    typ='monthly' if key=='monsoon' else 'annual'
    items.append(dict(id=key,title=title,unit='全球洋流',category='實證地圖',level='必備' if key=='monsoon' else '探究',codes=['地Ba-Ⅴ-2'],source='NOAA Global Drifter Program · CC BY 4.0｜GeoTeachAI 抽樣，Natural Earth 底圖',url='https://erddap.aoml.noaa.gov/gdp/erddap/info/drifter_'+typ+'means/index.html',references=list(dict.fromkeys(query(areas[k],m) for k,m,*_ in panels)),limit=note+' 氣候資料截至 2023-02-28，起年未列，非即時海況。'))
(D/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2))
