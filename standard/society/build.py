"""Build the three figures from checked-in GeoTeachAI data with Python 3."""
import csv
import hashlib
import json
from pathlib import Path
from html import escape

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
items = []
layers = json.loads((ROOT/'spatial/layers.json').read_bytes())


def layer(key):
    meta = layers[key]
    data = (ROOT/'spatial'/meta['file']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == meta['sha256']
    features = json.loads(data)['features']
    assert len(features) == meta['count']
    return features


def label(x,y,value,size=20,anchor='start',weight=400,ink='#182831'):
    if bw and ink=='#182831': ink='#222'
    add(f'<text x="{x}" y="{y}" fill="{ink}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')


def path(d,stroke='none',width=1,fill='none',extra=''):
    add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>')


def dot(x,y,r,color):
    add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}" stroke="white" stroke-width=".65"/>')


def build(key,title,codes,source,limit,columns,rows,draw):
    global add,bw,full,blank,blue,red,grid
    geo = draw == map_plot
    items.append(dict(id=key,unit='全球板塊' if geo else '人口地理',title=title,
                      category='實證地圖' if geo else '統計圖表',level='必備' if draw!=city_plot else '延伸',
                      codes=codes,source=source,limit=limit,
                      url=layers['quakes']['source'][0] if geo else 'https://data.gov.tw/dataset/77132'))
    with (OUT/f'{key}.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)
    for suffix in ('','-bw','-practice','-blank'):
        bw=suffix=='-bw'
        blank=suffix=='-blank'
        full=suffix in ('','-bw')
        blue,red,grid=('#555','#111','#ccc') if bw else ('#086981','#b63817','#cbd8dc')
        svg=[]
        add=svg.append
        add(f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif"><title>{escape(title)}</title><rect width="1200" height="820" fill="white"/>')
        label(44,54,title,34,weight=700)
        draw(rows)
        path('M44 722H1156',grid,2)
        label(44,757,limit,16 if len(limit)>60 else 18)
        label(44,793,'資料來源　'+source,16,ink='#555' if bw else '#41545c')
        add('</svg>')
        (OUT/f'{key}{suffix}.svg').write_text('\n'.join(svg),encoding='utf-8')


def continents():
    # Natural Earth 110m coastline segments, keyed by local feature IDs.
    coast={i['properties']['id']:i['geometry']['coordinates'] for i in layer('coasts')}
    closed=[c for c in coast.values() if c[0]==c[-1]]
    # Join the American and Afro-Eurasian rings. Close polar and dateline
    # pieces at the seam. IDs 91 and 95 are short overlapping fragments.
    closed.extend([coast[79]+coast[80][::-1]+coast[87]+coast[88],coast[93]+coast[94],
                   coast[98]+[[180,-90],[-180,-90]]])
    return closed+[coast[k] for k in (96,99,100,101,102)]


def map_plot(rows):
    if blank:label(44,96,'空白底圖｜僅保留海陸輪廓及經緯線',21)
    else:
        label(44,96,'2020–2024 年（UTC）　規模 ≥ 6　共 651 起',21)
        path('M635 88h45',blue,3)
        label(693,96,'板塊邊界',21)
        dot(843,88,5,red)
        label(861,96,'震央',21)
    label(1156,96,'等距圓柱投影',19,'end')
    add('<defs><clipPath id="earth"><rect x="60" y="131" width="1080" height="540"/></clipPath></defs><g clip-path="url(#earth)">')
    def geom(coords,off):
        return 'M'+' '.join(f'{150+3*x+off:.1f},{401-3*y:.1f}' for x,y in coords)
    for lines,land in [(continents(),True),([i['geometry']['coordinates'] for i in layer('plates')],False)]:
        for off in [0,1080]:
            d=''.join(geom(c,off)+('Z' if land else '') for c in lines
                      if min(x for x,y in c)*3+150+off<=1140 and max(x for x,y in c)*3+150+off>=60)
            if land:
                path(d,'#aaa' if bw else '#9daeb1',.7,'#eee' if bw else '#e1e9e7')
            elif not blank:
                path(d,blue,1.85)
        if land:
            for x in range(150,1140,180):
                path(f'M{x} 131v540',grid,.85)
            for y in range(221,670,90):
                path(f'M60 {y}h1080','#888' if y==401 else grid,1,extra='stroke-dasharray="5 4"')
    if not blank:
        for _,_,lon,lat,*rest in rows:
            dot(60+((lon+30)%360)*3,401-3*lat,3.35,red)
    add('</g>')
    path('M60 131h1080v540H60Z','#666')
    for n,t in enumerate(('0°','60°E','120°E','180°','120°W','60°W')):
        label(150+n*180,699,t,17,'middle')
    for n,t in enumerate(('60°N','30°N','0°','30°S','60°S')):
        label(54,227+n*90,t,17,'end')
    if full:
        for x,y,t in [(341,235,'歐亞板塊'),(210,362,'非洲板塊'),(660,385,'太平洋板塊'),(927,267,'北美洲板塊'),(1059,426,'南美洲板塊'),(585,498,'澳洲板塊'),(680,627,'南極洲板塊')]:
            label(x,y,t,18,'middle',700)


def symbol(x,y,senior):
    if senior:
        dot(x,y,7,red)
    else:
        path(f'M{x-6} {y-6}h12v12h-12Z','white',.6,blue)


def trend_plot(rows):
    label(44,103,'各年年底該年齡組人數 ÷ 同年全臺戶籍人口 × 100%',21)
    for x,t,senior in [(745,'0–14 歲',False),(959,'65 歲以上',True)]:
        path(f'M{x} 95h60',red if senior else blue,3,extra='' if senior else 'stroke-dasharray="9 5"')
        symbol(x+30,95,senior)
        label(x+74,103,t,20)
    def y(v): return 645-20*v
    for v in range(0,26,5):
        path(f'M112 {y(v)}H1127',grid if v else '#555')
        label(94,y(v)+7,f'{v}%',19,'end')
    for i,row in enumerate(rows):
        label(154+132*i,681,row[0],20,'middle')
    if blank:return
    for senior in (False,True):
        pts=[(154+132*i,float(r[7 if senior else 5])) for i,r in enumerate(rows)]
        path('M'+' '.join(f'{x},{y(v)}' for x,v in pts),red if senior else blue,3,extra='' if senior else 'stroke-dasharray="9 5"')
        for x,v in pts:
            symbol(x,y(v),senior)
            if full:
                label(x,y(v)+(-17 if senior else 33),f'{v:.2f}%',19,'middle',700,red if senior else blue)


def city_plot(rows):
    label(44,103,'各年齡組占該市年底戶籍人口的百分比',21)
    colors=[blue,'#eee' if bw else '#dbe9e9',red]
    for i,t in enumerate(('0–14 歲','15–64 歲','65 歲以上')):
        x=620+i*180
        path(f'M{x} 84h23v20h-23Z','#777',.6,colors[i])
        label(x+34,102,t)
    for v in range(0,101,10):
        x=142+v*9.8
        label(x,167,f'{v}%',18,'middle')
        path(f'M{x} 181V678',grid)
    for j,r in enumerate(rows):
        y=198+j*82
        label(122,y+36,r[0],22,'end',700)
        if blank:continue
        x=142
        for i,n in enumerate(r[2:5]):
            dx=n/r[1]*980
            path(f'M{x} {y}h{dx}v55h-{dx}Z','white',1,colors[i])
            if full:label(x+dx/2,y+35,f'{100*n/r[1]:.1f}%',19,'middle',700,'#222' if i==1 else 'white')
            x+=dx
        assert abs(x-1122)<1e-6


def age(key,records):
    a,b,c,d=[sum(int(r[k]) for r in records) for k in ('population','age0_14','age15_64','age65')]
    assert a==b+c+d and a>0
    return [key,a,b,c,d]+[f'{100*v/a:.4f}' for v in (b,c,d)]


def main():
    rows=[]
    for item in layer('quakes'):
        p=item['properties']
        assert 2020<=int(p['utc'][:4])<=2024 and p['mag']>=6
        rows.append([p['id'],p['utc'],*item['geometry']['coordinates'],p['mag'],p['mag_type'],p['depth_km']])
    assert len({r[0] for r in rows})==651
    build('pacific','全球板塊邊界與地震震央',['地Bb-Ⅴ-1','地Db-Ⅴ-3'],
          'USGS ComCat｜Natural Earth 1:110m｜PB2002 Peter Bird (2003) / Hugo Ahlenius, Nordpil via fraxen · ODC-By 1.0',
          '震央可重疊，規模類型可能不同。模型邊界不等同活動斷層，地震分布不能用來預測災損。',
          ['事件代碼','時間 UTC','經度 °','緯度 °','規模','規模類型','震源深度 km'],rows,map_plot)
    rows=[]
    for year in range(2018,2026):
        with (ROOT/f'library/data/ages/AGE{year}.csv').open(encoding='utf-8-sig') as f:
            records=list(csv.DictReader(f))
        assert len(records)==len({r['code'] for r in records})==368
        assert all(int(r['period'])==year and sum(int(r[k]) for k in ('age0_14','age15_64','age65'))==int(r['population']) for r in records)
        rows.append(age(year,records))
    cols=['戶籍人口（人）','0–14 歲（人）','15–64 歲（人）','65 歲以上（人）','0–14 歲（%）','15–64 歲（%）','65 歲以上（%）']
    source='內政部戶政司「村里戶數、單一年齡人口」資料集 77132，GeoTeachAI 彙整計算｜政府資料開放授權條款第 1 版'
    build('ageing','臺灣幼年與高齡人口占比的變化',['地Ad-Ⅳ-2','地Bc-Ⅴ-1'],source,
          '涵蓋臺澎金馬 368 個鄉鎮市區。圖中省略 15–64 歲組，兩條線的占比合計未達 100%。戶籍人口與常住人口可能不同。不可只憑占比判定人口轉型階段。',
          ['年底']+cols,rows,trend_plot)
    cities=[age(city,[r for r in records if r['name'].startswith(city)]) for city in ('臺北市','新北市','桃園市','臺中市','臺南市','高雄市')]
    build('cityages','2025 年底六都人口年齡結構',['地Ad-Ⅳ-2'],source,
          '各市長條全長均為 100%，無法比較人口總數。標示值經四捨五入，加總可能略有差異。戶籍人口與常住人口可能不同。不可只憑占比判定人口轉型階段。',
          ['2025 年底直轄市']+cols,cities,city_plot)
    (OUT/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
