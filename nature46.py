"""Printable transects and plate-distance exercises from published offline data."""
import csv
import json
import math
from hashlib import sha256
from html import escape
from itertools import groupby
from pathlib import Path

import nature42

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'nature46'
CC = 'https://creativecommons.org/licenses/by/4.0/'
HOME = 'https://hch-stack.github.io/GeoTeachAI/'
MODES = {'svg': ('', '彩色解答'), 'bw': ('-bw', '黑白解答'), 'practice': ('-practice', '學生練習')}
PROFILES = [
    ('central', '臺灣中部與兩側海底', 'tw', 120, 90, 270, 2000, '最低的取樣點在最高點的哪一側？兩點高程相差約幾公尺？'),
    ('north', '臺灣北部與兩側海底', 'tw', 180, 90, 270, 500, '最高的取樣點靠近哪條經線？從該點往東到最低點，下降約幾公尺？'),
    ('andes', '南美洲與安地斯山脈', 'south', 148, 0, 200, 2000, '從西向東讀圖，先遇到海底最低點或陸上最高點？兩點相差約幾公尺？')
]
# Only select uninterrupted runs of valid cells. Never replace missing values.
SECTIONS = {
    'africa': ('非洲氣候帶', 400, range(689, 88, -10), '從赤道附近向北到北緯 30° 附近，依序出現哪些氣候類型？'),
    'taiwan': ('臺灣中部一月降水', 30, range(25, 54), '最西與最東兩個格心各落在哪個雨量級距？能算出確切差值嗎？'),
    'australia': ('澳洲年平均降水', 35, range(6, 85), '從西向東，在哪個經度附近首次見到年平均降水量達 500 毫米的格心？'),
    'australia2024': ('澳洲單年降水', 355, range(65, 850, 10), '比較最西與最東兩個樣點。能據此推論長期降水分布嗎？')
}
LAYER = json.loads((ROOT/'spatial/layers.json').read_bytes())


def checked(path, digest=None):
    raw = (ROOT/path).read_bytes()
    if digest and sha256(raw).hexdigest() != digest:
        raise ValueError(f'來源版本不符 {path}')
    return raw


def profile(key, title, layer, j, start, end, tick, question):
    meta = LAYER[layer]
    path = 'spatial/' + meta['file']
    g = json.loads(checked(path, meta['sha256']))
    lat = round(g['y0'] + j*g['step'], 6)
    samples = [(round(g['x0'] + i*g['step'], 6), lat, g['rows'][j][i]) for i in range(start, end+1)]
    if not all(isinstance(z, (float, int)) and -12000 <= z <= 9000 for _, _, z in samples):
        raise ValueError('高程缺值或超出範圍')
    lo, hi = (op(samples, key=lambda row: row[2]) for op in (min, max))
    direction = '東' if lo[0] > hi[0] else '西'
    lat_text = f'{abs(lat):.3f}°{"N" if lat > 0 else "S"}'
    lon_text = f'{abs(hi[0]):.2f}°{"E" if hi[0] > 0 else "W"}'
    answer = f'最高點約在 {lon_text}（{hi[2]:,.1f} m），最低點在其{direction}側（{lo[2]:,.1f} m），高差約 {hi[2]-lo[2]:,.0f} m。'
    return dict(id=key, title=title+'地形剖面', period=meta['period'], source=meta['credit'],
                urls=meta['source'], inputs={path: meta['sha256']}, kind='elevation', tick=tick,
                question=question, answer=answer, fields=['經度（度）','緯度（度）','高程（公尺）'],
                method=f'沿 {lat_text} 由西向東，每隔 {round(g["step"]*60)} 角分取一格心，共 {len(samples)} 點。高程基準為 EGM2008，高差以原值計算。',
                limit='垂直方向誇大。折線連接取樣點，可能略過山頂或海溝最深處，不能直接量坡度。'), samples


def section(key, title, fixed, indices, question):
    _, period, source, limit, _ = nature42.MAPS[key]
    west, south, east, north, step = nature42.GRIDS[key]
    path = f'nature42/{key}.txt'
    data = checked(path)
    grid = data.decode().splitlines()
    if len(grid) != round((north-south)/step) or any(len(row) != round((east-west)/step) for row in grid):
        raise ValueError('格網範圍不符')
    africa = key == 'africa'
    if africa:
        names = ['Af、Am 雨林與季風','Aw 熱帶莽原','BW 沙漠','BS 半乾燥草原','Cs 溫帶夏乾','Cw、Cf 溫帶冬乾或無乾季','D、E 冷帶與寒帶']
    else:
        cuts = [10,20,40,80,160] if key == 'taiwan' else [250,500,750,1000,1500]
        names = [f'小於 {cuts[0]}'] + [f'{a} 至未滿 {b}' for a,b in zip(cuts,cuts[1:])] + [f'{cuts[-1]} 以上']
    samples = []
    for index in indices:
        i, j = (fixed, index) if africa else (index, fixed)
        code = int(grid[j][i])
        if not 1 <= code <= len(names):
            raise ValueError('樣線包含缺值或未定義類別')
        samples.append((round(west+(i+.5)*step, 4), round(north-(j+.5)*step, 4), code, names[code-1]))
    if africa:
        direction = f'{samples[0][0]}°E 由南向北'
        sequence = [c for c, group in groupby(r[2] for r in samples if r[1] > 0)]
        answer = '由南向北依序為 ' + ' → '.join(names[c-1] for c in sequence) + '。'
        # The categories are nominal. Show only those present, in encounter order.
        codes = list(dict.fromkeys(row[2] for row in samples))
    else:
        direction = f'{abs(samples[0][1])}°{"N" if samples[0][1]>0 else "S"} 由西向東'
        codes = list(range(len(names), 0, -1))
        if key == 'australia':
            first = next(r for r in samples if r[2] >= 3)
            answer = f'首個達標格心位於 {first[0]}°E，年平均降水量為 {first[3]} 毫米。'
        else:
            answer = f'西端為{samples[0][3]} 毫米，東端為{samples[-1][3]} 毫米。'
            answer += '只知道級距，無法算出確切差值。' if key=='taiwan' else '單年兩個樣點不足以判斷長期分布。'
    spacing = round(abs(indices.step)*step, 3)
    return dict(id=key, title=title+'樣線', period=period, source=source, urls=nature42.SOURCES[source].split(),
                inputs={path: sha256(data).hexdigest()}, kind='climate' if africa else 'rain',
                categories=[[code,names[code-1]] for code in codes],
                method=f'沿 {direction}，原格距 {step}°，每隔 {spacing}° 取一格心，共 {len(samples)} 點。每個方塊代表一個樣點。',
                question=question, answer=answer, limit=limit,
                fields=['經度（度）','緯度（度）','原格網代碼','氣候類型' if africa else '降水級距（毫米）']), samples


def quakes():
    from spatial.lab import classify
    path = 'spatial/results.json'
    data = checked(path)
    results = json.loads(data)
    inputs = {path: sha256(data).hexdigest()}
    for layer in ('quakes','plates'):
        info = LAYER[layer]
        if results['sha256'][layer] != info['sha256']:
            raise ValueError('量距結果與圖層版本不同')
        checked('spatial/'+info['file'], info['sha256'])
        inputs['spatial/'+info['file']] = info['sha256']
    events = results['events']['quakes']
    if (len(events) != LAYER['quakes']['count'] or len({r['id'] for r in events}) != len(events)
            or any(r['mag'] < 6 or r['year'] not in range(2020,2025) for r in events)):
        raise ValueError('地震事件不符')
    rows = []
    for year in range(2020,2025):
        stat, _ = classify(events, 'quakes', str(year), 100)
        if stat not in results['summary']:
            raise ValueError('事件統計不符')
        rows.append((year, stat['near'], stat['total'], stat['percent']))
    peak = max(rows, key=lambda r:r[1]/r[2])
    total = sum(r[2] for r in rows)
    near = sum(r[1] for r in rows)
    return dict(id='plates', title='全球規模 ≥ 6 地震與板塊邊界', period='2020–2024 UTC',
                source='USGS ComCat 公眾領域 · PB2002 Peter Bird (2003) / Hugo Ahlenius, Nordpil via fraxen · ODC-By 1.0',
                urls=LAYER['quakes']['source']+LAYER['plates']['source']+['https://opendatacommons.org/licenses/by/1-0/'],
                inputs=inputs, kind='plates', fields=['年份 UTC','距離 ≤ 100 公里事件數','全年事件數','占比（%）'],
                method='以各年全部入選事件為分母。量測震央至 PB2002 最近邊界的球面距離，忽略深度，包含 100 公里。',
                limit='規模類型可能不同。模型邊界與活動斷層有別，鄰近不能證明成因，事件占比也不能預測風險。',
                question='哪一年震央距板塊邊界 100 公里以內的占比最高？五年合計的占比是多少？',
                answer=f'{peak[0]} 年最高（{peak[3]}%）。五年共 {near} ÷ {total} ≈ {near/total:.2%}，以事件總數計算。'), rows


def text(x, y, value, size=19, anchor='start', weight=400):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'


def line(x, y, x2, y2, color='#cccccc', width=1):
    return f'<path d="M{x:.2f},{y:.2f}L{x2:.2f},{y2:.2f}" stroke="{color}" stroke-width="{width}"/>'


def degree(value, lat=False):
    if not value:
        return '0°'
    return f'{abs(value):g}°'+(('N' if value>0 else 'S') if lat else ('E' if value>0 else 'W'))


def graph(rec, rows, mono):
    color = '#303030' if mono else '#006a69'
    body = []
    if rec['kind'] == 'plates':
        body.append(text(48,186,'100 公里內事件數 ÷ 全年事件數',18))
        for t in range(0,101,20):
            x = 325 + t*6.6
            body.extend([line(x,202,x,518), text(x,551,f'{t}%',18,'middle')])
        for i,(year,n,total,pct) in enumerate(rows):
            y = 232+i*64
            width = n/total*660
            body.extend([text(48,y+8,year,22,'start',700), text(280,y+8,f'{n} / {total}',22,'end'),
                         f'<rect x="325" y="{y-17}" width="{width:.3f}" height="34" fill="{color}"/>',
                         text(340+width,y+7,pct+'%',20)])
        return ''.join(body)
    lat = rec['kind']=='climate'
    elevation = rec['kind']=='elevation'
    left = 130 if elevation else 310 if lat else 229
    x0, x1 = rows[0][int(lat)], rows[-1][int(lat)]
    def x(value):
        return left + (value-x0)*(1072-left)/(x1-x0)
    axis = '高程（公尺）' if elevation else '氣候類型' if lat else '降水量（毫米）'
    body.append(text(48,182,axis,19,'start',600))
    tick = 10 if lat or rec['id']=='andes' else .5 if elevation else .2 if rec['id']=='taiwan' else 5
    for i in range(math.ceil(x0/tick),math.floor(x1/tick)+1):
        pos = x(i*tick)
        body.extend([line(pos,200,pos,519,'#dddddd' if i else '#666666',2 if not i else 1),
                     text(pos,550,degree(i*tick,lat),17,'middle')])
    if elevation:
        step = rec['tick']
        low = math.floor(min(r[2] for r in rows)/step)*step
        high = math.ceil(max(r[2] for r in rows)/step)*step
        def y(value):
            return 514-312*(value-low)/(high-low)
        for t in range(low,high+1,step):
            body.extend([line(left,y(t),1072,y(t),'#888888' if not t else '#dddddd',2 if not t else 1),
                         text(left-14,y(t)+6,f'{t:,}',17,'end')])
        pts = ' '.join(f'{x(lon):.2f},{y(height):.2f}' for lon,_,height in rows)
        fill = '#dfdfdf' if mono else '#a6dbd1'
        body.extend([f'<polygon points="{left},{y(0)} {pts} 1072,{y(0)}" fill="{fill}"/>',
                     f'<polyline points="{pts}" stroke="{color}" stroke-linejoin="round" stroke-width="3" fill="none"/>'])
    else:
        categories = rec['categories']
        band = 316/len(categories)
        labels = {}
        for i,(code,name) in enumerate(categories):
            y = 200 + (i+.5)*band
            labels[code] = y
            body.extend([text(left-22,y+6,name,17,'end'),line(left-8,y,1081,y)])
        cell = (1072-left)/(len(rows)-1)
        for row in rows:
            pos = x(row[int(lat)])
            width = min(21,cell-1)
            body.append(f'<rect x="{pos-width/2:.2f}" y="{labels[row[2]]-12:.2f}" width="{width:.2f}" height="24" fill="{color}"/>')
    return ''.join(body)


def render(rec, rows, mode):
    student = mode == 'practice'
    meta = {k:v for k,v in rec.items() if k!='answer' or not student}
    accent = '#333333' if mode!='svg' else '#006a69'
    title = rec['title']+' ｜ '+rec['period']
    answer = '我的判讀' if student else '參考判讀'
    return ''.join([
        '<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-Hant" width="1140" height="770" viewBox="0 0 1140 770" font-family="Noto Sans CJK TC, sans-serif" fill="#222222" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(rec["method"]+rec["question"]+meta.get("answer",""))}</desc>',
        '<metadata>'+escape(json.dumps(meta,ensure_ascii=False))+'</metadata>',
        '<rect width="1140" height="770" fill="#ffffff"/>',line(48,14,1092,14,accent,6),
        text(48,61,title,30,'start',700), text(1092,58,MODES[mode][1],18,'end'),
        text(48,108,rec['question'],23,'start',600),text(48,143,rec['method'],17),
        graph(rec, rows, mode!='svg'),line(48,577,1092,577,accent,2),
        text(48,620,answer,19,'start',700),
        line(162,628,1092,628,'#555555') if student else text(162,620,rec['answer'],19),
        text(48,670,rec['limit'],17),text(48,708,rec['source'],16),
        text(48,743,'HgeoH · GeoTeachAI 取樣、整理與製圖 · 教學文字 CC BY 4.0 · '+HOME+'nature46/#'+rec['id'],15),
        '</svg>'])


STYLE = """
body{margin:auto;max-width:1030px;padding:1.2rem;font:17px/1.7 system-ui,sans-serif;color:#173538;background:#fafaf6}
h1,h2{line-height:1.35}a{color:#006555;text-underline-offset:.2em}nav{display:flex;flex-wrap:wrap;gap:.55rem 1.3rem}
article{padding:1rem 0 2rem;border-top:1px solid #afc4bf;margin-top:2rem;scroll-margin-top:1rem}
img{width:100%;height:auto;display:block}summary{cursor:pointer;color:#006555;margin:1rem 0}
table{border-collapse:collapse;width:100%;font-size:1rem}td,th{text-align:left;padding:.35em;border-bottom:1px solid #afc4bf}
details{overflow:auto}header nav a{padding:.35em .55em;background:#e2efeb}
a:focus-visible,summary:focus-visible{outline:3px solid #974915;outline-offset:3px}
@media print{header,article>*:not(.sheet){display:none}body{background:white;padding:0}article{break-inside:avoid;padding:0;border:0;margin:0}article+article{break-before:page}img{max-height:92vh;object-fit:contain}}
"""


def page(pairs, practice=False):
    heading = '自然地理讀圖練習' + ('｜學生版' if practice else '')
    switch = '<a href="index.html">教師版</a>' if practice else '<a href="practice.html">整份學生版（列印用）</a><a href="index.json">圖表目錄 JSON</a>'
    nav = ''.join(f'<a href="#{r["id"]}">{r["title"]}</a>' for r,_ in pairs)
    body = [f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{heading}｜GeoTeachAI</title>
<style>{STYLE}</style><main><header id="top"><nav><a href="../index.html">GeoTeachAI</a>
<a href="../nature42/index.html">對照氣候、降水與河川地圖</a>{switch}</nav><h1>{heading}</h1>
<p>先看樣線方向、單位與資料期間，再讀圖作答。點圖放大，展開表格可查逐點數值。列印本頁時每張圖各占一頁。</p>
<nav aria-label="跳至題目">{nav}</nav><p>轉用時請保留圖中署名。HgeoH 的教學文字採 <a href="{CC}">CC BY 4.0</a>，各資料依原授權使用。<a href="../NOTICE.md">署名說明</a></p></header>''']
    for rec, rows in pairs:
        key = rec['id']
        src = Path(rec['practice' if practice else 'svg']).name
        desc = rec['method'] + ('' if practice else rec['answer'])
        body.append(f'''<article id="{key}"><h2>{rec['title']}｜{rec['period']}</h2><p>{rec['question']}</p>
<a class="sheet" href="{src}"><img src="{src}" alt="{escape(desc)}" width="1140" height="770"></a>
<p>{rec['limit']}</p><nav>''')
        for mode,(_,label) in MODES.items():
            if not practice or mode=='practice':
                body.append(f'<a download href="{Path(rec[mode]).name}">{label} SVG</a>')
        body.append(f'<a download href="{key}.csv">讀圖數據 CSV</a><a href="#top">回目錄</a></nav>')
        body.append('<details><summary>讀圖數據與來源</summary><p>'+rec['method']+'</p><p>'+rec['source']+'</p><nav>')
        for url in rec['urls']:
            host = url.split('/')[2]
            label = {'www.ngdc.noaa.gov':'NOAA 高程樣本', 'earthquake.usgs.gov':'USGS 地震目錄',
                     'raw.githubusercontent.com':'PB2002 邊界', 'opendatacommons.org':'ODC-By 1.0',
                     'creativecommons.org':'CC BY 4.0','www.chc.ucsb.edu':'CHIRPS 降水資料'}.get(host)
            if host=='doi.org':
                label = 'Beck 等人資料集' if 'figshare' in url else '研究論文'
            body.append(f'<a href="{escape(url)}">{label or host}</a>')
        if key in SECTIONS:
            body.append(f'<a href="../nature42/index.html#{key}">對照分布圖</a>')
        elif key=='plates':
            body.append('<a href="../spatial/lab.html?topic=quakes&amp;year=all&amp;km=100">對照震央分布圖</a>')
        body.append('</nav><table><caption>'+rec['title']+'</caption><thead><tr>'+''.join(f'<th scope="col">{f}</th>' for f in rec['fields'])+'</tr></thead><tbody>')
        for row in rows:
            body.append('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>')
        body.append('</tbody></table></details></article>')
    return ''.join(body) + '</main></html>\n'


def publish():
    OUT.mkdir(exist_ok=True)
    pairs = [profile(*p) for p in PROFILES] + [section(k,*v) for k,v in SECTIONS.items()] + [quakes()]
    for rec, rows in pairs:
        key = rec['id']
        rec.update(credit='HgeoH · GeoTeachAI 取樣、整理與製圖', teaching_license=CC, csv=f'nature46/{key}.csv')
        with (OUT/(key+'.csv')).open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(rec['fields'])
            writer.writerows(rows)
        for mode,(suffix,_) in MODES.items():
            rec[mode] = f'nature46/{key}{suffix}.svg'
        for mode in MODES:
            (OUT/Path(rec[mode]).name).write_text(render(rec,rows,mode),encoding='utf-8')
    records = [rec for rec,_ in pairs]
    (OUT/'index.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for name in ('index','practice'):
        (OUT/(name+'.html')).write_text(page(pairs,name=='practice'),encoding='utf-8')
    return records


if __name__ == '__main__':
    publish()
