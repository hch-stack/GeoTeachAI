"""Build figures offline. Pass --verify-moi to recheck the original 2025 snapshot."""
from pathlib import Path
from html import escape
from bisect import bisect_right
import csv, hashlib, io, json, sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
items=[]
# Dec 2025, MOI 77132, sex totals by five-year groups ending with 100+.
counts=[(353613,330399),(483955,450842),(550471,512610),(507119,465983),
        (600272,551332),(773172,717522),(823739,771237),(808771,775043),
        (934500,954413),(978049,1020299),(840213,893229),(856943,907970),
        (847888,916393),(755618,844473),(619521,722942),(356952,440607),
        (196895,272604),(113102,185184),(44864,79273),(14323,21269),(2421,3107)]
moi=json.loads((ROOT/'official/sources.json').read_bytes())['twlocalhomes2025']


def verify_moi():
    from urllib.request import urlopen
    with urlopen(moi['download'],timeout=40) as response:
        data=response.read()
    assert hashlib.sha256(data).hexdigest()==moi['raw_sha256']
    rows=csv.reader(io.StringIO(data.decode('utf-8-sig')))
    assert next(rows)[8:]==[str(i)+'歲'+('以上' if i==100 else '')+'-'+s for i in range(101) for s in ('男','女')]
    sums=[0]*202
    ids=set()
    for r in rows:
        assert r[0]=='11412' and len(r)==210 and r[1] not in ids
        ids.add(r[1])
        ages=list(map(int,r[8:]))
        assert [sum(ages),sum(ages[::2]),sum(ages[1::2])]==list(map(int,r[5:8]))
        sums=[a+b for a,b in zip(sums,ages)]
    assert len(ids)==7752
    assert counts==[(sum(sums[i:i+10:2]),sum(sums[i+1:i+10:2])) for i in range(0,202,10)]


def label(x,y,t,size=20,anchor='middle',bold=False,color='#222'):
    add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(t))}</text>')


def line(d,stroke='#333',width=1,fill='none',extra=''):
    add(f'<path d="{d}" stroke="{stroke}" stroke-width="{width}" fill="{fill}" {extra}/>')


def build(key,title,category,codes,source,url,limit,columns,rows,draw,refs=None):
    global add,bw,full,blank,blue,red,pale
    items.append(dict(id=key,title=title,category=category,level='必備',codes=codes,
                      unit='全球板塊' if key=='margins' else '人口地理',
                      source=source,url=url,limit=limit,references=refs or []))
    with (OUT/f'{key}.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)
    for s in ('','-bw','-practice','-blank'):
        bw=s=='-bw'
        full=s in ('','-bw')
        blank=s=='-blank'
        blue,red,pale=('#444','#111','#eee') if bw else ('#006580','#b63d1d','#dcefed')
        svg=[]
        add=svg.append
        add(f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820" font-family="Noto Sans CJK TC,Microsoft JhengHei,sans-serif"><title>{escape(title)}</title><rect width="1200" height="820" fill="white"/>')
        label(40,53,title,34,'start',True)
        draw(rows)
        line('M40 720H1160','#bbb')
        label(40,757,limit,18,'start')
        label(40,792,'資料來源　'+source,16,'start')
        add('</svg>')
        (OUT/f'{key}{s}.svg').write_text('\n'.join(svg),encoding='utf-8')


def pyramid(rows):
    label(600,96,'臺澎金馬　戶籍人口共 23,299,132 人　｜　單位為萬人',21)
    for x,t in [(300,'男性'),(600,'年齡（歲）'),(900,'女性')]:
        label(x,137,t,20,bold=True)
    for sign,base,color in [(-1,545,blue),(1,655,red if not bw else '#999')]:
        for tick in range(0,121,20):
            x=base+sign*tick*4
            line(f'M{x} 150V659','#ddd' if tick else '#333')
            label(x,687,tick,18)
        for j,row in enumerate(rows):
            y=635-j*24
            if sign==-1:label(600,y+16,row[0],16)
            if blank:continue
            n=row[1 if sign==-1 else 2]
            width=sign*n/2500
            line(f'M{base} {y}h{width}v20h{-width}Z','none',0,color)
            if full:
                label(base+width+sign*8,y+16,f'{n/10000:.2f}',16,'end' if sign==-1 else 'start')


def transition(rows):
    label(40,102,'自然增加率 ＝ 粗出生率 − 粗死亡率',22,'start')
    for i,t in enumerate(('粗出生率','粗死亡率')):
        x=740+220*i
        line(f'M{x} 95h64',red if i else blue,4,extra='stroke-dasharray="10 6"' if i else '')
        label(x+78,102,t,21,'start')
    for i,(phase,birth,death,growth) in enumerate(rows):
        x=100+260*i
        label(x+130,172,phase,23,bold=True)
        if i:line(f'M{x} 195V575','#aaa',1,extra='stroke-dasharray="4 4"')
        if full:
            label(x+130,621,'自然增加率'+growth,22,bold=True)
            label(x+130,657,birth+'、'+death,18)
    line('M100 195V575H1140','#444',2)
    label(68,217,'高')
    label(68,571,'低')
    label(1140,698,'時間 →',19,'end')
    if blank:return
    birth='M100 236L180 226 263 244 360 233 C450 229 560 232 620 246 S750 465 880 488 L1140 496'
    death='M100 261L180 245 263 271 360 257 C454 261 478 467 620 493 S800 510 880 514 L1140 516'
    line(birth+' L1140 516 880 514 C800 510 762 519 620 493 C478 467 454 261 360 257 L263 271 180 245 100 261Z','none',0,pale)
    line(birth,blue,5)
    line(death,red,5,extra='stroke-dasharray="13 8"')
    if full:label(593,368,'自然增加率',21,bold=True)


def margins(rows):
    label(40,102,'俯視圖　｜　粗線表示板塊邊界，箭頭表示兩側板塊的相對運動方向。',21,'start')
    for i,(name,motion,feature,example) in enumerate(rows):
        x=220+380*i
        label(x,180,name if full else '甲乙丙'[i],27,bold=True)
        add(f'<g transform="translate({x} 352)">')
        line('M-165 -132H165V132H-165Z','#777',1,'white' if blank else pale)
        if not blank:
            line('M0 -132H165V132H0Z','#777',1,'#fafafa' if bw else '#f8e9d7')
        line('M0 -132V132','#222',5)
        if not blank:
            for sign,angle in [(-1,[0,180,270][i]),(1,[180,0,90][i])]:
                line('M-49 -6H15V-19L50 0 15 19V6H-49Z','none',0,blue if sign<0 else red,
                     f'transform="translate({82*sign} 0) rotate({angle})"')
        add('</g>')
        if full:
            label(x,540,motion,23,bold=True)
            label(x,587,feature,19)
            label(x,654,example,21,color=blue)
        else:
            for y in (558,632):line(f'M{x-132} {y}h264','#aaa')


def density(rows):
    label(40,96,'人口 ÷ 陸地面積（人／平方公里）',21,'start')
    label(1160,96,'Equal Earth 等積投影　EPSG:8857',19,'end')
    add('<defs><pattern id="nodata" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="white"/><path d="M0 6L6 0" stroke="#777" stroke-width="1.3"/></pattern></defs>')
    colors=(['#fafafa','#ccc','#999','#666','#222'] if bw else ['#f5f3db','#badfd1','#65b4b0','#297996','#133757'])+['url(#nodata)']
    for i,(code,name,value,group) in enumerate(rows):
        rings=world[i][3]
        d=''.join('M'+' '.join(f'{600+x*.000031:.1f},{372+y*.000031:.1f}' for x,y in ring)+'Z' for ring in rings)
        line(d,'#666',.55,'white' if blank else colors[bins.index(group)],'fill-rule="evenodd"')
    for i,t in enumerate(bins):
        x=30+191*i
        line(f'M{x} 661h38v26h-38Z','#666',.8,colors[i])
        label(x+49,682,t if full or i==5 else '______',18,'start')


if __name__=='__main__':
    if '--verify-moi' in sys.argv:verify_moi()
    assert sum(a+b for a,b in counts)==23299132
    assert sum(a+b for a,b in counts[13:])==4673155
    build('pyramid','2025 年底臺灣人口金字塔','統計圖表',['地Ad-Ⅳ-2'],
          '內政部戶政司「村里戶數、單一年齡人口」77132，GeoTeachAI 依性別與年齡加總｜政府資料開放授權條款第 1 版',
          moi['source'],'每組跨五歲，最上組含所有滿 100 歲者。圖中人數以萬人為單位，四捨五入至小數點後兩位。戶籍與常住人口可能不同。',
          ['年齡（歲）','男性（人）','女性（人）'],[('100+' if i==20 else f'{5*i}–{5*i+4}',a,b) for i,(a,b) in enumerate(counts)],pyramid,[moi['download']])
    build('transition','人口轉型模型的前四個階段','理論模型',['地Bc-Ⅴ-1'],
          'Max Roser（2023），Our World in Data，Demographic Transition，依前四階段概念重繪',
          'https://ourworldindata.org/demographic-transition',
          '曲線只表示相對高低，階段寬度不代表實際年數。模型省略遷移，各地的轉型路徑可能不同。',
          ['階段','粗出生率','粗死亡率','自然增加率'],
          [('第一階段','出生率高','死亡率高','低'),('第二階段','出生率高','死亡率下降','上升'),
           ('第三階段','出生率下降','死亡率低','下降'),('第四階段','出生率低','死亡率低','低')],transition)
    build('margins','聚合、張裂與錯動型板塊邊界','概念示意圖',['地Bb-Ⅴ-1'],
          'NOAA Ocean Exploration，What are the different types of plate tectonic boundaries?　GeoTeachAI 依概念繪製',
          'https://oceanexplorer.noaa.gov/facts/plate-boundaries.html',
          '箭頭長短不表示速度。例子只代表局部邊界，實際運動方向可能斜交，俯視圖未呈現隱沒深度。',
          ['邊界類型','相對運動','地質作用','例子'],
          [('聚合型','向邊界靠攏','可發生隱沒或大陸碰撞','喜馬拉雅山脈'),
           ('張裂型','向兩側分離','岩漿上升凝固形成新地殼','大西洋中洋脊'),
           ('錯動型','沿邊界水平滑移','沿斷層錯移，常伴隨地震','聖安地列斯斷層')],margins)
    world=json.loads((ROOT/'geo/world.json').read_bytes())
    names=json.loads((ROOT/'geo/world-tw.json').read_bytes())
    with (ROOT/'official/wdienpopdnst2023.csv').open(encoding='utf-8-sig') as f:
        data={row['地區']:row['數值'] for row in csv.DictReader(f)}
    assert len(data)==214 and data.keys()<={r[0] for r in world}
    bins=['未滿 10','10 至未滿 50','50 至未滿 100','100 至未滿 300','300 以上','無資料']
    rows=[(k,names[k],data.get(k,''),bins[bisect_right([10,50,100,300],float(data[k])) if k in data else 5]) for k,*_ in world]
    build('density','2023 年世界人口密度分布','實證地圖',['地Bc-Ⅴ-2','地Ka-Ⅴ-1'],
          '世界銀行 WDI，EN.POP.DNST（FAO 等）｜Natural Earth 1:50m，GeoTeachAI 簡化國界',
          'https://data.worldbank.org/indicator/EN.POP.DNST',
          '按國家或地區平均，無法呈現境內差異。斜線表示沒有對應數值，部分小島因比例尺而難以辨識。',
          ['底圖代碼','國家或地區','2023 年人口密度（人／平方公里）','分級'],rows,density,['https://www.naturalearthdata.com/'])
    (OUT/'items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
