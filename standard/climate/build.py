"""Offline comparison charts from GeoTeachAI's checked POWER and CWA snapshots."""
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from html import escape
import csv, json, sys
from xml.etree import ElementTree as ET

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from atlas45 import series, DAYS

def load(path):
    return json.loads((ROOT/path).read_bytes())

world = {}
for code in ['CL05','CL16','CL17','CL18']:
    packet = load(f'api/ready/{code}.json')
    assert packet['rows'] == load('api/'+code+'.json')
    for name, coord, t, p in series(packet):
        rows = [r for r in packet['rows'] if r[0]==name]
        lon,lat = rows[0][1:3]
        url, = [u for u in packet['source'] if f'longitude={lon}&latitude={lat}&' in u]
        daily = [D(r[5]) for r in sorted(rows,key=lambda x:int(x[3]))]
        assert all(d*days==total for d,days,total in zip(daily,DAYS,p))
        world[name] = (coord,t,p,url,daily)

taiwan = {}
cwa = load('review/C11.json')['sources'][0]
with (ROOT/'inquiry/normal.csv').open(encoding='utf-8-sig') as f:
    table = {(s,k,period):v for s,k,period,*v in list(csv.reader(f))[1:]}
for station in load('spatial/stations.json'):
    name = station['name']
    if name not in ['臺北','宜蘭','高雄','嘉義','阿里山','玉山']:
        continue
    assert station['period']=='1991~2020'
    def field(k):
        values = table[name,k,station['period']]
        assert list(map(float,values))==station[k] and len(values)==13
        return list(map(D,values[:12]))
    taiwan[name] = (f"站號 {station['id']}　海拔 {station['station_m']} m",
                    field('氣溫_攝氏'),field('降水量_毫米'),cwa,None)

def one(n):
    return n.quantize(D('0.1'), rounding=ROUND_HALF_UP)

def draw(item, sites, limits, mode):
    tw = item['unit']=='臺灣氣候'
    blank = mode=='-blank'
    labels = mode in ('','-bw')
    ink,temp,rain,grid = (('#152e43','#bc471f','#176d91','#c6d5db') if not mode
                          else ('#151515','#111111','#606060','#cccccc'))
    period = '1991–2020 年測站常年值' if tw else '2001–2025 年格網平均'
    title = item['title']
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="850" viewBox="0 0 1320 850" role="img" xml:lang="zh-Hant">',
           f'<title>{title}｜{period}</title><desc>上圖為月均溫折線，下圖為月降水量長條，三欄採相同刻度。</desc>',
           '<rect width="1320" height="850" fill="white"/>',
           f'<g fill="{ink}" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif">']
    def text(x,y,s,size=18,anchor='start',bold=False,color=ink):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{700 if bold else 400}" fill="{color}">{escape(str(s))}</text>')
    def line(x,y,end,col=grid,width=1):
        out.append(f'<path d="M{x} {y} H{end}" stroke="{col}" stroke-width="{width}"/>')
    text(36,54,title,33,bold=True)
    text(1284,51,period,22,'end')
    line(36,78,1284,ink,2)
    low,high,step,top = limits
    for j,(name,(coord,t,p,url,daily)) in enumerate(sites.items()):
        x = 78+j*422
        assert low<=min(t)<=max(t)<=high and 0<=min(p)<=max(p)<=top
        text(x-42,125,name if labels else '樣點 '+'甲乙丙'[j],26,bold=True)
        if labels:
            text(x+360,124,coord,17,'end')
        else:
            line(x+74,128,x+360,ink)
        text(x-42,175,'月均溫（°C）',19,bold=True,color=temp)
        text(x-42,449,('' if tw else '估計')+'月降水量（mm）',19,bold=True,color=rain)
        for v in range(low,high+1,step):
            y = 202+160*(high-v)/(high-low)
            line(x,y,x+360,ink if v==0 else grid,1.5 if v==0 else 1)
            text(x-10,y+4,v,16,'end')
        for v in range(5):
            y=658-45*v
            line(x,y,x+360,ink if not v else grid)
            text(x-10,y+6,v*top//4,17,'end')
        points = []
        for i,(a,b) in enumerate(zip(t,p)):
            cx=x+15+i*30
            for y in [387,683]:
                text(cx,y,i+1,16,'middle')
            if not blank:
                cy=202+160*(high-float(a))/(high-low)
                points.append(f'{cx},{cy:.3f}')
                h=float(b)*180/top
                out.append(f'<rect x="{cx-10}" y="{658-h:.4f}" width="20" height="{h:.4f}" fill="{rain}"><title>{i+1} 月　{one(b)} mm</title></rect>')
                out.append(f'<circle cx="{cx}" cy="{cy:.3f}" r="4.5" fill="{temp}"><title>{i+1} 月　{a} °C</title></circle>')
        if points:
            out.append(f'<polyline points="{" ".join(points)}" stroke="{temp}" fill="none" stroke-width="3"/>')
        text(x-42,387,'月',14)
        text(x-42,683,'月',16)
        if labels:
            text(x-42,727,f'氣溫年較差 {one(max(t)-min(t))} °C',19,bold=True)
            text(x+360,727,f'降水最多在 {p.index(max(p))+1} 月',19,'end',True)
        else:
            line(x-42,731,x+360,grid)
    line(36,755,1284,ink,1.5)
    text(36,791,item['limit'],18)
    text(36,824,'資料來源　'+item['source'],17)
    out.append('</g></svg>')
    svg='\n'.join(out)
    tree=ET.fromstring(svg)
    assert len(tree.findall('.//{*}circle'))==(0 if blank else 36)
    assert len(tree.findall('.//{*}rect'))==(1 if blank else 37)
    (OUT/(item['id']+mode+'.svg')).write_text(svg,encoding='utf-8')

items=[]
def make(key,title,names,limits,level='必備',note=''):
    tw=key.startswith('tw')
    sites = {name:(taiwan if tw else world)[name] for name in names.split()}
    item=dict(id=key,title=title,unit='臺灣氣候' if tw else '全球氣候',category='統計圖表',level=level,
              codes=['地Ac-Ⅳ-2','地Ba-Ⅴ-1'] if tw else ['地Ba-Ⅴ-1','地Ba-Ⅴ-3'],
              source='中央氣象署｜臺灣測站氣候統計，1991–2020 年。政府資料開放授權條款第 1 版。' if tw else
                     'NASA POWER Climatology v2.10.2 · MERRA-2 · CC BY 4.0｜2001–2025 年，GeoTeachAI 換算月量並繪圖。',
              limit=note if tw else '格網平均值無法代表整座城市。估計月降水量採每日平均量乘當月平均天數，2 月按 28.24 天計算。',
              url=cwa if tw else 'https://power.larc.nasa.gov/docs/services/api/temporal/climatology/')
    items.append(item)
    for mode in ('','-bw','-practice','-blank'):
        draw(item,sites,limits,mode)
    with (OUT/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['代號','地名','測站資訊' if tw else '查詢座標','期間','月份','月均溫°C']+
                        (['月降水量mm'] if tw else ['平均每日降水量mm','平均天數','估計月降水量mm'])+['來源網址'])
        for letter,(name,(coord,t,p,url,daily)) in zip('甲乙丙',sites.items()):
            for i in range(12):
                writer.writerow([letter,name,coord,'1991–2020' if tw else '2001–2025',i+1,t[i]]+
                                ([p[i]] if tw else [daily[i],DAYS[i],one(p[i])])+[url])

make('world-rain','世界氣候比較｜降水的季節分布','新加坡 曼谷 雅典',(0,40,10,320))
make('world-range','歐洲由西向東的氣溫年較差','倫敦 華沙 莫斯科',(-20,30,10,120),'延伸')
make('tw-season','臺灣北部、東北部與南部的降水季節變化','臺北 宜蘭 高雄',(0,40,10,600),
     note='各站僅代表當地。臺北站於 1992 年 2 月至 1997 年 8 月暫遷臺北師院。常年值無法呈現個別年份的天氣。')
make('tw-height','臺灣不同海拔測站的氣溫與降水','嘉義 阿里山 玉山',(-10,40,10,1000),'延伸',
     '三站的緯度相近，坡向及地形仍有差異。站間溫差不能直接推算全臺各地的氣溫垂直遞減率。')
(OUT/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
