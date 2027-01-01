"""Rebuild locally with python farm42.py. Use --verify for a read-only live check."""
import argparse
from html import escape
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'farm42'
ROOT = 'https://hch-stack.github.io/GeoTeachAI/farm42/'
AFA = 'https://agr.afa.gov.tw/afa/pgcropcity.jsp'
NOTICE = 'https://www.afa.gov.tw/cht/index.php?code=list&ids=1013'
CREDIT = '農業部農糧署「農情報告資源網」縣市作物查詢，GeoTeachAI 整理繪製'
RIGHTS = ('僅摘錄統計事實並自行繪圖。引用請保留來源、年期、欄名與整理者。'
          '農糧署全球資訊網的開放宣告限其適用範圍，未確認另站報表整份重製權。原表僅提供官方連結。')
NAMES = {'602': '鳳梨', '102': '落花生', '601': '香蕉', '305': '茶'}
YEARS = range(2021, 2026)
# County rows only. The 2022 and 2023 totals in the township series differ.
PINE = {
    'pineapple': ('屏東縣', [124749302, 113440276, 116268921, 105221622, 100120404]),
    'pineapple-khh': ('高雄市', [54063154, 52678803, 50071612, 51800894, 49959247]),
    'pineapple-tnn': ('臺南市', [59965833, 56991131, 54819342, 48780530, 45606032]),
    'pineapple-ntc': ('南投縣', [51932238, 47527018, 42790054, 43451960, 44035987]),
    'pineapple-cyi': ('嘉義縣', [51835262, 51871282, 52380703, 47226842, 38647672]),
}
BARS = {
    'peanut': ('102', '雲林、彰化落花生產量', [('雲林縣',35007453), ('彰化縣',7423920)],
               '雲林縣多收 27,583,533 公斤。比較單位面積產量，請另查每公頃收量。'),
    'banana': ('601', '香蕉結實面積前五名', [('屏東縣',4019.23), ('南投縣',2435.01),
               ('高雄市',2251.85), ('嘉義縣',2072.34), ('臺南市',915.58)],
               '原表列 21 縣市，未列「收穫面積」。不能用結實面積或種植面積代答收穫面積。'),
    'tea': ('305', '茶葉產量前五名', [('南投縣',9149806), ('嘉義縣',1785310),
            ('新北市',452191), ('屏東縣',422774), ('新竹縣',421229)],
            '取原表「茶」的 18 縣市收量排序。產量排名無法說明品質或產值。'),
}


def source(code, year):
    return f'{AFA}?accountingyear={year-1911}&item=03&crop={code}&city=00'


def verify():
    """Compare the chosen points and rankings with all reported counties, in memory."""
    from monitor_taiwan import Table, download, number
    def query(code, year, xls=False):
        url = source(code,year) + ('&isPrint=Y' if xls else '')
        p = Table()
        p.feed(download(url).decode('utf-8-sig'))
        p.close()
        area = '結實面積' if code in ('601','602') else '收穫面積'
        if p.rows[1:4] != [[f'年度：{year-1911}', '期作：全年作', '作物：'+NAMES[code], '縣市：全部'],
                           ['縣市名稱','種植面積',area,'每公頃收量','收量'], ['公頃','公頃','公斤','公斤']]:
            raise ValueError('欄位或查詢條件改變 '+url)
        if p.rows[-1][0] != '合計':
            raise ValueError('缺合計列 '+url)
        data = {}
        for name, _, ha, _, kg in p.rows[4:-1]:
            name = name.replace('台','臺')
            n = number(ha if code=='601' else kg)
            if name in data or not name.endswith(('市','縣')) or n is None or n < 0:
                raise ValueError('縣市或數值異常 '+url)
            data[name] = float(n)
        print(year, NAMES[code], len(data), '縣市', url)
        return data

    for i, year in enumerate(YEARS):
        data = query('602',year)
        for county, values in PINE.values():
            if data[county] != values[i]:
                raise ValueError(f'{year} {county}鳳梨收量改變')
    for key, (code, title, facts, _) in BARS.items():
        data = query(code,2025)
        if len(data) != {'102':20,'601':21,'305':18}[code]:
            raise ValueError(title+'縣市數改變')
        if key == 'peanut':
            if query(code,2025,True) != data:
                raise ValueError('下載與頁面收量不符')
            selected = [(n,data[n]) for n,_ in facts]
        else:
            selected = sorted(data.items(), key=lambda x:-x[1])[:5]
        if selected != facts:
            raise ValueError(title+'原值或名次改變')
    print('八份縣市表及落花生下載版核對通過。')


def record(key):
    if key in PINE:
        county, values = PINE[key]
        title = county+'鳳梨歷年產量'
        code = '602'
        note = ('2022、2023 年縣市原值各比本站 23 筆鄉鎮合計少 1 公斤。採縣市原值，差異原因未確認。'
                if county=='屏東縣' else '採縣市原值，勿混加鄉鎮數據。比較不同圖時請留意縱軸起點。')
        points = [(year, county, value) for year, value in zip(YEARS, values)]
    else:
        code, title, rows, note = BARS[key]
        points = [(2025, name, n) for name,n in rows]
    field, unit = ('結實面積','公頃') if key=='banana' else ('收量','公斤')
    return dict(id=key, title=title, chart='折線圖' if key in PINE else '長條圖',
                url=ROOT+'index.html#'+key, svg=ROOT+key+'.svg', bw=ROOT+key+'-bw.svg',
                crop=NAMES[code], code=code, season='全年作', field=field, unit=unit,
                note=note, rows=[dict(year=y, county=c, value=v, source=source(code,y)) for y,c,v in points])


def fmt(n):
    return f'{n:,.2f}' if isinstance(n,float) else f'{n:,}'


def render(r, bw=False):
    line = r['id'] in PINE
    rows = r['rows']
    ink, muted, accent, grid = (('#111','#333','#111','#bbb') if bw else
                                ('#162e42','#41576a','#006d68','#cbd9dd'))
    years = '2021–2025' if line else '2025'
    title = years+' 年'+r['title']
    desc = ' '.join([r['note'], CREDIT, RIGHTS, NOTICE]+list(dict.fromkeys(row['source'] for row in rows)))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 560" width="1060" height="560" '
           'font-family="Noto Sans CJK TC, Microsoft JhengHei, sans-serif" role="img" aria-labelledby="t d">',
           f'<title id="t">{title}</title><desc id="d">{escape(desc)}</desc>',
           '<rect width="1060" height="560" fill="#fff"/>']
    def label(x,y,msg,size=22,color=ink,anchor='start',weight=400):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" '
                   f'font-size="{size}" font-weight="{weight}">{escape(str(msg))}</text>')
    label(42,54,title,34,ink,'start',700)
    label(42,96,f"全年作　·　{r['field']}（{r['unit']}）",23,accent)
    if line:
        low, step = (90,10) if r['id']=='pineapple' else (30,10)
        label(1018,96,f'縱軸自 {low:,},000,000 公斤起',19,muted,'end')
        for i in range(5):
            y = 424-72*i
            svg.append(f'<path d="M170 {y}H1018" stroke="{grid}" stroke-width="2"/>')
            label(154,y+7,fmt((low+i*step)*1000000),19,muted,'end')
        coords = [(230+178*i,round(424-(row['value']/1e6-low)*72/step,2)) for i,row in enumerate(rows)]
        points = ' '.join(f'{x},{y}' for x,y in coords)
        svg.append(f'<polyline points="{points}" fill="none" stroke="{accent}" stroke-width="5"/>')
        for i, ((x,y),row) in enumerate(zip(coords,rows)):
            svg.append(f'<circle cx="{x}" cy="{y}" r="8" stroke="{accent}" stroke-width="4" fill="#fff"/>')
            nearby = coords[max(0,i-1):i+2]
            label_y = round(y-19-0.42*(y-min(pt[1] for pt in nearby)))
            svg.append(f'<rect x="{x-71}" y="{label_y-21}" width="142" height="28" fill="#fff"/>')
            label(x,label_y,fmt(row['value']),22,ink,'middle',700)
            label(x,463,row['year'],22,muted,'middle')
        foot = '採縣市表原值。鄉鎮加總可能有尾差。'
    else:
        n = len(rows)
        maximum = max(row['value'] for row in rows)
        svg.append(f'<path d="M164 132V462" stroke="{muted}" stroke-width="2"/>')
        for i,row in enumerate(rows):
            y = 297+(i-(n-1)/2)*(330/n)
            w = round(670*row['value']/maximum,2)
            h = 62 if n==2 else 35
            label(137,y+9,row['county'],26,ink,'end')
            svg.append(f'<rect x="164" y="{y-h/2}" width="{w}" height="{h}" fill="{accent}"/>')
            label(180+w,y+9,fmt(row['value']),26,ink,'start',700)
        foot = {'banana':'原表為結實面積。無法據此判定收穫面積排名。','peanut':'兩縣全年總收量，單位為公斤。','tea':'按全年總收量排序。'}[r['id']]
    label(42,505,foot+'未列地區不補零。',19,muted)
    label(42,538,CREDIT+'　·　作物代碼 '+r['code'],18,muted)
    return ''.join(svg)+'</svg>'


def section(r):
    key = r['id']
    title = r['title']
    years = '2021–2025' if key in PINE else '2025'
    rows = ''.join(f'<tr><td>{p["year"]}</td><td>{p["county"]}</td><td>{fmt(p["value"])}</td>'
                   f'<td><a href="{escape(p["source"])}">原表</a></td></tr>' for p in r['rows'])
    extra = ''
    if key == 'peanut':
        extra = (f'<p><a href="{escape(source("102",2025))}&amp;isPrint=Y">下載農糧署落花生原始資料（XLS）</a>'
                 '　檔案內容為 HTML 表格，可用瀏覽器檢視。</p>')
    if key == 'pineapple':
        extra = '<p><a href="../official/groups/twlocal602harvest.html">另查鳳梨鄉鎮資料</a></p>'
    if key == 'tea':
        extra = '<p><a href="../stock41/FARM305C-2.svg">2025 年茶葉產量分布圖</a></p>'
    return f"""<section id="{key}"><h2>{years} 年{title}</h2>
<p>{r['note']}</p>{extra}
<a href="{key}.svg"><img width="1060" height="560" src="{key}.svg" alt="{title}，數值與原始來源見下表"></a>
<p><a download href="{key}.svg">下載彩色 SVG</a>　<a download href="{key}-bw.svg">下載黑白 SVG</a>　<a href="#top">回目錄</a></p>
<table><caption>農糧署全年作 · {r['crop']}（{r['code']}）</caption>
<thead><tr><th>年份</th><th>縣市</th><th>{r['field']}（{r['unit']}）</th><th>來源</th></tr></thead>
<tbody>{rows}</tbody></table></section>"""


def publish():
    records = [record(k) for k in ('pineapple', *BARS, *list(PINE)[1:])]
    OUT.mkdir(exist_ok=True)
    for r in records:
        for bw in (False,True):
            file = r['id']+('-bw.svg' if bw else '.svg')
            (OUT/file).write_text(render(r,bw),encoding='utf8')
    packet = dict(credit=CREDIT, rights=RIGHTS, notice=NOTICE,
                  limit='縣市表全年作，未列不補零，排除合計。只列選圖數值。',
                  peanut_xls=source('102',2025)+'&isPrint=Y', charts=records)
    (OUT/'index.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    menu = ''.join(f'<a href="#{r["id"]}">{r["title"]}</a>' for r in records)
    page = """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>臺灣農作物縣市比較｜GeoTeachAI</title>
<style>body{max-width:840px;margin:2rem auto;padding:0 4%;font:18px/1.65 system-ui,sans-serif;color:#162e42}
a{color:#006864;text-underline-offset:.22em}nav{display:flex;gap:.6rem 1.3rem;flex-wrap:wrap}
h1,h2{line-height:1.3}img{display:block;width:100%;height:auto}section,footer{border-top:1px solid #bbced0;margin-top:2em;padding-top:.2em}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:.35em;text-align:right;border-bottom:1px solid #d6e1e4}
caption,th:first-child,td:first-child{text-align:left}th{background:#edf6f4}
@media(max-width:500px){body{font-size:16px}table{font-size:14px}}
@media print{nav,section p a,header{display:none}section{break-inside:avoid;margin:0}body{font-size:13px}img{max-width:170mm}}</style>
</head><body><header id="top"><a href="../agriculture.html">← 臺灣農業資料</a><h1>臺灣農作物縣市比較</h1>
<p>農業部農糧署全年作縣市原表。點圖放大，或下載黑白版列印。未列縣市不補零，排名排除合計列。</p>"""
    page += f'<nav>{menu}</nav><p><a href="index.json">圖表數值及來源 JSON</a>　<a href="#credit">引用與重查</a></p></header>'
    page += ''.join(section(r) for r in records)
    page += f"""<footer id="credit"><h2>引用與重查</h2><p>{CREDIT}。{RIGHTS}
<a href="{escape(NOTICE)}">查閱農糧署全球資訊網開放宣告</a></p>
<p>若原表連結失效，請到<a href="https://agr.afa.gov.tw/afa/pgcropcity_cond.jsp">縣市作物查詢</a>，選民國 110 至 114 年中的對應年份、全年作、作物及全部縣市。</p>
<p>在專案根目錄用 <code>python farm42.py</code> 離線重建。用 <code>python farm42.py --verify</code> 連線比對，保留現有數值。</p></footer></body></html>"""
    (OUT/'index.html').write_text(page,encoding='utf8')
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
    else:
        publish()
