"""Paired climate diagrams, generated offline from the project's POWER packets."""
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'atlas45'
DAYS = [31, Decimal('28.24'), 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
SOURCE = 'NASA POWER Climatology API v2.10.2 · MERRA-2 · CC BY 4.0'
LIMIT = '25 年格網平均，非測站實測或 30 年標準常年值。兩點不能代表全區，解釋成因還需地形、風向等證據。'
METHOD = '估計月降水量＝該月平均每日降水量 × 該月平均天數（2 月按 28.24 天）。'
# Each prompt is tied to a comparison visible at the printed precision.
LESSONS = {
    'CL37': ('非洲', '同在低緯度，哪個樣點 7 月較涼？兩地氣溫差多少？', '阿迪斯阿貝巴較涼，氣溫相差約 18.5 °C。可再查高程資料，檢驗地勢的影響。'),
    'CL38': ('非洲', '兩地降水最多的月份相同嗎？哪裡的高峰較高？', '都在 8 月達到高峰。蒙羅維亞約 400 mm，約為塞內加爾達卡市的兩倍。'),
    'CL39': ('非洲', '比較 1 月和 7 月，哪個月的東西岸降水差距較大？', '7 月差距較大。東岸圖阿馬西納約 125 mm，西岸穆龍達瓦僅約 5 mm。'),
    'CL40': ('非洲', '南半球冬季的 6 至 8 月，哪裡的月均溫都低於 20 °C？', '內陸高原的哈拉雷。印度洋岸的貝拉在這三個月都高於 20 °C。'),
    'CL41': ('非洲', '比較 3 至 5 月的降水量，兩地各在哪個月最多？', '恩德培在 4 月、蒙巴薩在 5 月最多。兩地到 6 月降水量都明顯下降。'),
    'CL42': ('非洲', '兩地緯度相近，哪裡的氣溫年較差較小？', '沿海的鯨灣港約 4.5 °C，小於內陸溫荷克的約 11.8 °C。年較差為最高與最低月均溫之差。'),
    'CL45': ('南美洲', '兩地都靠近赤道，哪裡全年月均溫都低於 20 °C？', '高地的基多全年約 17 至 18 °C。低地的瓜亞基爾全年高於 25 °C。'),
    'CL46': ('南美洲', '比較巴西東北部兩地，6 月降水量相差多少？', '大西洋岸的雷西費約 261.3 mm，內陸的彼得羅利納約 11.7 mm，相差約 249.6 mm。'),
    'CL47': ('南美洲', '南半球冬季的 6 至 8 月，哪裡每月降水都少於 20 mm？', '安地斯山麓的門多薩。東側平原的布宜諾斯艾利斯同期每月都超過 50 mm。'),
    'CL48': ('亞洲', '哈薩克兩地的 1 月與 7 月溫差，何處較大？', '較北的阿斯塔納約差 38 °C，南側奇姆肯特約差 31 °C。'),
    'CL49': ('亞洲', '兩地 7 月均溫相近，降水量也相近嗎？', '兩地均溫都約 28 °C，比斯凱克降水約 20 mm，杜尚貝僅約 2 mm。'),
    'CL50': ('亞洲', '比較 3 月與 7 月，兩地較熱的月份也是較多雨的月份嗎？', '兩地都是 7 月較熱、3 月降水較多。只看降水圖無法判斷綠洲的灌溉水源。'),
    'CL51': ('亞洲', '兩地 1 月與 7 月的氣溫差距，哪個月較大？', '1 月兩地相差約 14 °C，7 月僅差約 1 °C。若要討論水體調節，還須考慮緯度等因素。'),
    'CL43': ('中美洲與加勒比海', '同在北緯 10° 附近，哪一岸 1 至 3 月降水較少？', '太平洋岸的蓬塔雷納斯在這三個月都少於 20 mm，加勒比海岸的利蒙都超過 90 mm。'),
    'CL44': ('中美洲與加勒比海', '比較兩地的 1 月與 7 月均溫，哪裡的季節差異較大？', '哈瓦那兩個月相差約 7 °C，京斯敦約差 2 °C。'),
    'CL29': ('大洋洲', '山脈西側的霍基蒂卡和東側的基督城，何處全年每月降水都超過 100 mm？', '霍基蒂卡。基督城每月都少於 100 mm，可另查盛行風向與地形，判讀迎風面。'),
    'CL30': ('大洋洲', '兩個南太平洋島嶼樣點的降水高峰分別在幾月？', '蘇瓦在 3 月，阿皮亞在 1 月。兩地的 7 至 8 月降水量都比 1 至 3 月少。'),
    'CL52': ('大洋洲', '新幾內亞南北兩地中，哪裡 7 至 9 月每月降水都少於 50 mm？', '南側的莫士比港。北側的馬當在這三個月每月都超過 70 mm。'),
    'CL53': ('大洋洲', '兩地降水最少的月份是否相同？該月降水量相差多少？', '都在 9 月最少。維拉港約 58.5 mm，荷尼阿拉約 107.4 mm，相差約 48.9 mm。'),
    'CL54': ('大洋洲', '兩地月均溫變化都小，1 月的降水量是否也接近？', '富納富提約 325 mm，塔拉瓦約 212 mm，兩地相差超過 100 mm。'),
    'CL55': ('大洋洲', '比較 1 月與 7 月，哪裡的冬雨、夏乾特徵較明顯？', '伯斯。南半球冬季的 7 月降水約 128 mm，夏季的 1 月約 18 mm。'),
    'CL56': ('大洋洲', '哪個樣點離赤道較遠？它在 1 月和 7 月的均溫是否都較低？', '南島的達尼丁離赤道較遠，這兩個月都比北島的奧克蘭冷。'),
    'CL33': ('跨半球', '羅馬與智利聖地牙哥的暖季各落在年中或年初？同期降水有何共同特徵？', '羅馬年中較暖，聖地牙哥年初較暖。兩地暖季的降水量都比各自的冷季少。'),
    'CL34': ('跨半球', '比較 2 月與 8 月，兩地較暖的月份相同嗎？', '北半球的檀香山在 8 月較暖，南半球的努美阿在 2 月較暖。氣候圖無法直接顯示風向。'),
}


def series(packet):
    if (packet['period'] != '2001–2025 年格網氣候統計' or packet['access'] != 'snapshot'
            or 'CC BY 4.0' not in packet['terms'] or 'v2.10.2' not in packet['credit']
            or packet['fields'] != ['樣點', '查詢經度', '查詢緯度', '月', '二公尺均溫攝氏', '平均每日降水毫米']):
        raise ValueError('請核對 POWER 資料版本、欄位和授權')
    sites = {}
    for name, lon, lat, month, t, p in packet['rows']:
        coords = Decimal(lon), Decimal(lat)
        point, months = sites.setdefault(name, (coords, {}))
        m = int(month)
        if (point != coords or m in months or not 1 <= m <= 12 or
                not -90 <= Decimal(t) <= 60 or not 0 <= Decimal(p) <= 100):
            raise ValueError('樣點座標、月份或數值異常')
        months[m] = Decimal(t), Decimal(p) * DAYS[m-1]
    urls = [parse_qs(urlsplit(u).query) for u in packet['source']]
    sources = {(Decimal(q['longitude'][0]), Decimal(q['latitude'][0])) for q in urls}
    if len(sites) != 2 or len(sources) != 2 or sources != {pair[0] for pair in sites.values()}:
        raise ValueError('樣點須與原始查詢對應')
    result = []
    for name, ((lon, lat), months) in sites.items():
        if len(months) != 12:
            raise ValueError('缺月不得補零')
        coord = f"{abs(lat)}°{'N' if lat >= 0 else 'S'}   {abs(lon)}°{'E' if lon >= 0 else 'W'}"
        t, p = zip(*(months[m] for m in range(1, 13)))
        result.append((name, coord, t, p))
    return result


def text(x, y, caption, size=18, anchor='start', weight=400, color='inherit'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(caption))}</text>')


def render(record, points, mode):
    practice = mode == 'practice'
    ink, temp, rain, grid, band = (
        ('#16334a', '#b63e27', '#22789a', '#bbccd3', '#edf5f6') if mode == 'svg'
        else ('#111111', '#111111', '#666666', '#bbbbbb', '#f3f3f3'))
    title = record['title'] + (' · 學生練習' if practice else ' · 雙城氣候比較')
    prompt = record['question']
    answer = '' if practice else record['answer']
    metadata = {k: record[k] for k in ('ids', 'urls', 'credit', 'terms', 'csv', 'period')}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="844" viewBox="0 0 1200 844" '
        'xml:lang="zh-Hant" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape("、".join(record["places"]))}。上圖為月均溫，下圖為估計月降水量。{escape(prompt+answer)}</desc>',
        f'<metadata>{escape(json.dumps(metadata, ensure_ascii=False))}</metadata>',
        '<rect width="1200" height="844" fill="white"/>',
        f'<g font-family="Noto Sans CJK TC, Microsoft JhengHei, sans-serif" fill="{ink}">',
        text(35, 47, title, 31, weight=700),
        text(1165, 44, record['period']+'  /  '+record['ids'][0], 20, 'end'),
        f'<path d="M35 68H1165" stroke="{ink}" stroke-width="2"/>',
    ]
    low = -20 if min(min(site[2]) for site in points) < 0 else 0
    top = max(max(site[3]) for site in points)
    step = next(n for n in (5, 10, 20, 25, 40, 50, 60, 80, 100) if n*4 >= top)
    for j, (name, coord, temps, totals) in enumerate(points):
        x0 = 86 + 580*j
        parts.extend([text(x0-50, 108, name, 27, weight=700), text(x0+492, 106, coord, 19, 'end')])
        for line, values, base, end, tick, y, label, color in (
            (True, temps, low, 40, 10, 162, '月均溫（°C）', temp),
            (False, totals, 0, 4*step, step, 405, '估計月降水量（mm）', rain),
        ):
            parts.append(text(x0-50, y-22, label, 18, weight=700, color=color))
            def ypos(value):
                return y + 160 * (end-float(value)) / (end-base)
            for v in range(base, end+1, tick):
                gy = ypos(v)
                parts.append(text(x0-12, gy+6, v, 17, 'end'))
                parts.append(f'<path d="M{x0} {gy}h492" stroke="{ink if v == 0 else grid}"/>')
            marks = []
            for i, value in enumerate(values):
                x = x0 + 20.5 + 41*i
                py = ypos(value)
                shown = value.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
                parts.append(text(x, y+184, shown, 15, 'middle', color=ink))
                if line:
                    marks.append(f'{x},{py:.3f}')
                    parts.append(f'<circle cx="{x}" cy="{py:.3f}" r="4.5" fill="{color}"/>')
                else:
                    parts.append(f'<rect x="{x-13}" y="{py:.3f}" width="26" height="{y+160-py:.3f}" fill="{color}"/>')
                    parts.append(text(x, 619, i+1, 18, 'middle', 700))
            if line:
                parts.append(f'<polyline points="{" ".join(marks)}" fill="none" stroke="{color}" stroke-width="3"/>')
        parts.append(text(x0-12, 619, '月', 18, 'end'))
    parts.extend([
        f'<rect x="35" y="638" width="1130" height="99" fill="{band}"/>',
        text(54, 673, prompt, 22, weight=700),
        f'<path d="M54 724H1144" stroke="{ink}"/>' if practice else text(54, 714, answer, 20),
        text(35, 767, METHOD+'  同圖兩地刻度相同，跨圖比較請先核對刻度。', 17),
        text(35, 796, LIMIT, 17),
        text(35, 825, SOURCE+'  /  GeoTeachAI 換算與製圖  ·  '+record['csv'], 16),
        '</g></svg>'])
    return '\n'.join(parts)


def page(records):
    body = ['''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>世界雙城氣候比較圖｜GeoTeachAI</title>
<style>
body{max-width:65rem;margin:auto;padding:2rem 5%;font:1rem/1.65 system-ui,sans-serif;color:#16334a}
a{color:#006753;text-underline-offset:.2em}article{border-top:1px solid #bbccd3;padding:1em 0}
h3,p{margin:.25em 0}nav{display:flex;flex-wrap:wrap;gap:.4em 1em}h2{margin-top:1.8em}
</style><main><nav><a href="../">GeoTeachAI</a><a href="../stock41/index.html">單點氣候圖</a>
<a href="index.json">圖表目錄 JSON</a></nav><h1>世界雙城氣候比較圖</h1>
<p>2001–2025 年。上排折線讀月均溫（°C），下排長條讀估計月降水量（mm）。同圖兩地刻度相同，跨圖請核對刻度。學生版保留數據與問題，教師版附參考答案。</p>''',
            f'<p>{SOURCE}。{METHOD}{LIMIT}</p><nav>']
    regions = list(dict.fromkeys(r['region'] for r in records))
    body.extend(f'<a href="#r{i}">{region}</a>' for i, region in enumerate(regions))
    body.append('</nav>')
    for i, region in enumerate(regions):
        body.append(f'<h2 id="r{i}">{region}</h2>')
        for r in records:
            if r['region'] != region:
                continue
            code = r['ids'][0]
            body.append(f'<article id="{code}"><h3><a href="{code}.svg">{escape(r["title"])}</a> · {escape("、".join(r["places"]))}</h3>'
                        f'<p>{escape(r["question"])}</p><nav>')
            for mode, name in [('svg', '彩色'), ('bw', '黑白'), ('practice', '學生練習')]:
                body.append(f'<a download href="{Path(r[mode]).name}">{name} SVG</a>')
            body.append(f'<a href="../cards/{code}.txt">資料卡 {code}</a><a href="../samples/{code}.csv">原始欄位 CSV</a></nav></article>')
    return ''.join(body) + '</main></html>\n'


def build():
    OUT.mkdir(exist_ok=True)
    records = []
    for code, (region, question, answer) in LESSONS.items():
        d = json.loads((ROOT / 'api' / 'ready' / f'{code}.json').read_bytes())
        if d['card'] != code:
            raise ValueError('氣候卡號不符')
        points = series(d)
        record = dict(title=d['title'], ids=[code], region=region, places=[p[0] for p in points],
                      source=SOURCE, urls=d['source'], credit=d['credit'], terms=d['terms'], csv=d['csv'],
                      period=d['period'], limit=LIMIT, method=METHOD, question=question, answer=answer)
        for mode, suffix in [('svg', ''), ('bw', '-bw'), ('practice', '-practice')]:
            name = f'{code}{suffix}.svg'
            record[mode] = f'atlas45/{name}'
            (OUT / name).write_text(render(record, points, mode), encoding='utf-8')
        records.append(record)
    (OUT / 'index.json').write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (OUT / 'index.html').write_text(page(records), encoding='utf-8')
    return records


if __name__ == '__main__':
    build()
