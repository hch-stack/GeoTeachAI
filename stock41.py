"""Publish a small, offline selection of official chart.py and print_svg.py output."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from print_svg import print_svg

OUT = Path("stock41")
CLIMATE = tuple(f"CL{n:02}" for n in (*range(1, 29), 31, 32, 35, 36))
CLIMATE_SECTIONS = {
    "CL01": "亞洲", "CL11": "非洲", "CL16": "歐洲與俄羅斯", "CL20": "北美洲",
    "CL24": "南美洲", "CL27": "澳洲", "CL31": "極地", "CL35": "臺灣與那霸",
}
FARMS = ("FARMRICEC", "FARM305C", "FARM601C", "FARM602C", "FARM201C")
GROUPS = (
    ("people", "臺灣與世界人口", ("C08", "C02"),
     "臺灣取 2025 年底戶籍人口，世界各經濟體取 2022 年資料。分位數圖的級距依各圖資料而定。未配對地區不計為零。"),
    ("farm", "臺灣縣市農業", FARMS,
     "2025 全年作。圓面積表示公頃或公斤，圓心只標示縣市。面積可重複計作，稻穀總產量為六類稻作加總。"),
    ("climate", "世界氣候", CLIMATE,
     "NASA POWER 2001–2025 年格網平均。折線讀左軸氣溫（°C），長條讀右軸估計月雨量（mm）。日均量乘當月平均天數，二月按 28.24 天換算。各圖刻度可能不同。"),
)


def source_for(packet, route):
    """Match the grid coordinates instead of relying on source URL order."""
    if route["params"]["chart"] != "climate":
        return packet["source"][0]
    place = route["params"]["place"]
    rows = [row for row in packet["rows"] if row[0] == place]
    if sorted(int(row[3]) for row in rows) != list(range(1, 13)):
        raise ValueError(f"{place} 的氣候資料未完整涵蓋十二個月")
    coords = {(float(row[1]), float(row[2])) for row in rows}
    matches = []
    for url in packet["source"]:
        query = parse_qs(urlsplit(url).query)
        if coords == {(float(query["longitude"][0]), float(query["latitude"][0]))}:
            matches.append(url)
    if len(matches) != 1:
        raise ValueError(f"{place} 的格網來源無法唯一配對")
    return matches[0]


def check_license(packet):
    license_url = ("https://creativecommons.org/licenses/by/4.0/"
                   if packet["card"] in CLIMATE + ("C02",) else "https://data.gov.tw/license")
    if (packet["access"] != "snapshot" or not packet["credit"] or
            license_url not in packet["terms"] or not packet["source"]):
        raise ValueError(f'{packet["card"]} 資料或授權狀態已變動，請重新查核')


def page(records, sections):
    nav = "".join(f'<a href="#{key}">{title}</a>' for key, title, *_ in GROUPS)
    return f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>現成教學圖表下載｜GeoTeachAI</title>
<style>
body{{max-width:64rem;margin:auto;padding:1.5rem 5% 4rem;color:#183b36;background:#fafaf7;font:1rem/1.65 system-ui,sans-serif}}
h1,h2,p{{margin:.45em 0}}a{{color:#006753;text-underline-offset:.23em}}
nav,article,span{{display:flex;gap:.5rem 1.1rem;flex-wrap:wrap;align-items:center}}
section{{margin:2em 0}}h3{{margin:1.3em 0 .4em}}article{{justify-content:space-between;gap:.25rem;padding:.65rem 0;border-top:1px solid #cbdcd6}}
small{{font-size:.85rem;color:#516862}}span a{{padding:.25rem 0}}
a[download]{{font-weight:650}}summary{{cursor:pointer}}details{{margin-top:1rem;overflow-wrap:anywhere}}
@media(max-width:54rem){{article{{display:block}}span{{gap:1rem}}}}
</style>
<main id="top"><a href="../">GeoTeachAI 地理教學 AI</a>
<h1>現成教學圖表</h1>
<p>本頁 {len(records)} 組統計圖及兩張疊圖。點圖名預覽彩圖，選彩色或黑白下載。列印時請按紙張大小縮放並保留圖源。</p>
<nav><a href="../gallery/index.html">現成圖庫</a><a href="../nature42/index.html">氣候與河川</a><a href="../boundary42/index.html">各國行政區</a><a href="../farm42/index.html">農作物比較</a></nav>
<nav><a href="#tw">臺灣縣市</a><a href="#plates">板塊與震央</a>{nav}<a href="index.json">統計圖 JSON 目錄</a></nav>
<section id="tw"><h2>臺灣縣市</h2>
<article><a href="tropic.svg">臺灣縣市界與北回歸線｜無地名</a>
<span><a download href="tropic.svg">彩色</a><a download href="tropic-bw.svg">黑白</a>
<a href="../blank.html?base=tw-county&amp;title=0&amp;grid=0">空白底圖</a>
<a href="../gis/county.geojson">縣市界圖資</a></span></article>
<small>北回歸線約為北緯 23.44°。含臺澎金馬，部分遠離島未顯示。縣市界由內政部村里界合併簡化。</small></section>
<section id="plates"><h2>板塊與震央</h2>
<article><a href="plates.svg">全球板塊界線與地震震央｜2020–2024 年，規模 6 以上</a>
<span><a download href="plates.svg">彩色</a><a download href="plates-bw.svg">黑白</a>
<a href="plates.json">圖源與限制</a></span></article>
<small>PB2002 板塊模型、USGS ComCat 震央、Natural Earth 陸地。太平洋置中，每一點代表一次地震。</small></section>
{''.join(sections)}
<a href="#top">回到頁首</a></main></html>'''


def publish():
    # ready.publish() writes the matching packet checksums and official renderer.
    import geoteach
    prefix = geoteach.SITE + "stock41/"
    records, sections, files = [], [], {}
    for group, heading, keys, intro in GROUPS:
        articles, credits = [], {}
        if group == "climate":
            anchors = "".join(f'<a href="#{code}">{region}</a>' for code, region in CLIMATE_SECTIONS.items())
            articles.append(f'<nav aria-label="氣候圖地區">{anchors}</nav>')
        for key in keys:
            if key in CLIMATE_SECTIONS:
                articles.append(f'<h3 id="{key}">{CLIMATE_SECTIONS[key]}</h3>')
            packet = geoteach.load_packet(key, Path(f"api/ready/{key}.json").read_bytes())
            check_license(packet)
            credits[packet["credit"]] = packet["terms"]
            for route in packet["routes"]:
                if route["geo"] == "town":
                    continue
                source = source_for(packet, route)
                number = route["number"]
                svg, *_ = geoteach.plot(packet, number)
                name = f"{key}-{number}"
                # Retain the full attribution and source URL when the SVG travels alone.
                details = [packet["credit"], packet["terms"], source, packet["limit"]]
                if route["geo"]:
                    boundary = packet["boundaries"][route["geo"]]
                    details.extend(boundary[field] for field in ("credit", "terms", "source"))
                    credits[boundary["credit"]] = boundary["terms"]
                desc = escape(" ".join(details))
                svg = svg.replace(">", f"><desc>{desc}</desc>", 1)
                files[name + ".svg"] = svg
                files[name + "-bw.svg"] = print_svg(svg)
                records.append(dict(id=key, title=route["title"], url=route["url"],
                                    svg=prefix + name + ".svg", bw=prefix + name + "-bw.svg",
                                    source=source))
                articles.append(f'''<article id="{name}">
<div><small>{key}</small>　<a href="{name}.svg">{escape(route["title"])}</a></div>
<span><a download href="{name}.svg">彩色</a><a download href="{name}-bw.svg">黑白</a>
<a href="{escape(route["url"])}">製圖</a><a href="{escape(source)}">原始來源</a>
<a href="../data/{key}.html">資料卡</a></span></article>''')
        rights = "".join(f"<p>{escape(c)} {escape(t)}</p>" for c, t in credits.items())
        sections.append(f'''<section id="{group}"><h2>{heading}</h2><p>{intro}</p>
{''.join(articles)}<details><summary>署名與授權</summary>{rights}</details></section>''')
    files.update(plate_files(geoteach.SITE))
    files.update(tropic_files())
    files["index.json"] = json.dumps(records, ensure_ascii=False, separators=(",", ":"))
    files["index.html"] = page(records, sections)
    if sum(len(text.encode()) for text in files.values()) > 20_000_000:
        raise ValueError("預繪圖目錄超過 20 MB")
    OUT.mkdir(exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")



def plate_files(site):
    """Use the same published snapshots as the map workshop and GIS catalog."""
    catalog = json.loads(Path("spatial/layers.json").read_text())
    layers = {}
    for key, license_tag in (("plates", "ODC-By 1.0"), ("quakes", "公眾領域")):
        entry = catalog[key]
        path = "spatial/" + entry["file"]
        raw = Path(path).read_bytes()
        if sha256(raw).hexdigest() != entry["sha256"] or license_tag not in entry["credit"]:
            raise ValueError(f"{path} 的檔案或授權需要複查")
        layers[key] = json.loads(raw)["features"]
        if len(layers[key]) != entry["count"]:
            raise ValueError(f"{path} 筆數與目錄不符")
    world = json.loads(Path("workshop/world.json").read_text())
    land = world["paths"]["land"]
    # workshop/prepare.py uses 1000 x 500, with (-180°,90°) at the top left.
    if (world["w"], world["h"]) != (1000, 500) or sha256(land.encode()).hexdigest() != (
            "ce86f035051c8eed7d4b99181364a7f7057621436e336667a0c31004d7390e70"):
        raise ValueError("請重新核對陸地層的投影、比例與版本")

    # PB2002 already cuts at ±180°. Do not join the pieces with world-spanning chords.
    segments = {}
    for feature in layers["plates"]:
        geom = feature["geometry"]
        points = tuple(map(tuple, geom["coordinates"]))
        if (geom["type"] != "LineString" or len(points) < 2 or
                any(not (-180 <= x <= 180 and -90 <= y <= 90) for x, y in points) or
                any(abs(a[0] - b[0]) > 180 for a, b in zip(points, points[1:]))):
            raise ValueError("PB2002 線段超出地圖或未在 180° 分段")
        segments[points] = "M" + " ".join(f"{x*4:.2f},{(90-y)*4:.2f}" for x, y in points)

    dots, seen, years = [], set(), Counter()
    for feature in layers["quakes"]:
        event = feature["properties"]
        geom = feature["geometry"]
        lon, lat = geom["coordinates"]
        when = datetime.fromisoformat(event["utc"])
        if when.tzinfo is None:
            raise ValueError("地震缺少時區資訊")
        when = when.astimezone(timezone.utc)
        if (geom["type"] != "Point" or not (-180 <= lon <= 180 and -90 <= lat <= 90)
                or not (2020 <= when.year <= 2024 and event["mag"] >= 6)
                or not event["mag_type"] or event["id"] in seen):
            raise ValueError("地震的座標、時間、規模或事件碼不符")
        seen.add(event["id"])
        years[when.year] += 1
        tooltip = f'{when:%Y-%m-%d %H:%M:%S} UTC · {event["mag"]} {event["mag_type"]} · {event["id"]}'
        dots.append(f'<circle cx="{80+(lon%360)*4:.3f}" cy="{150+(90-lat)*4:.3f}" r="3.8">'
                    f'<title>{escape(tooltip)}</title></circle>')

    prefix = site + "stock41/plates"
    meta = dict(title="全球板塊界線與地震震央", svg=prefix+".svg", bw=prefix+"-bw.svg",
                projection="等距圓柱投影，北朝上。中央經線 180°，左右圖緣均為 0°。高緯度變形較大。",
                period="2020-01-01 至 2024-12-31 UTC", events=len(dots), annual=dict(sorted(years.items())),
                selection="USGS ComCat 地震事件，規模 ≥ 6。規模無單位，保留各事件原規模類型，不統稱芮氏規模。",
                method=f"板塊界線原有 {len(layers['plates'])} 筆，完全相同座標序列只繪一次，共 {len(segments)} 條。180° 兩側按原圖層分段銜接。每個事件碼繪一個等大圓點。",
                limit="震央可能重疊，點的大小不代表規模、深度或災情。板塊界線為全球模型，不能定位活動斷層或據以預測地震。地震目錄日後可能修訂。",
                layers={key:dict(catalog[key], url=site+"spatial/"+catalog[key]["file"]) for key in layers})
    meta["layers"]["land"] = dict(
        credit="Natural Earth v5.1.2 1:50m，公眾領域。GeoTeachAI 合併並簡化國家與地區面，僅供定位。",
        source=["https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson"],
        url=site+"workshop/world.json", field="paths.land", path_sha256=sha256(land.encode()).hexdigest())
    return {"plates.json": json.dumps(meta, ensure_ascii=False, indent=2),
            "plates.svg": plate_svg(meta, land, "".join(segments.values()), "".join(dots), False),
            "plates-bw.svg": plate_svg(meta, land, "".join(segments.values()), "".join(dots), True)}


def plate_svg(meta, land, lines, dots, mono):
    ink, sea, ground, grid, fault, dot, label = (
        ("#111", "#fff", "#ddd", "#bbb", "#454545", "#000", "#555") if mono else
        ("#153446", "#eff7fc", "#c4ddd5", "#a9c7d4", "#006782", "#cb3d1b", "#466a75"))
    # Move the eastern and western hemispheres to opposite halves and clip at Greenwich.
    gridlines = "".join(f"M{x} 150v720" for x in range(200, 1520, 120))
    gridlines += "".join(f"M80 {y}h1440" for y in range(270, 870, 120))
    axes = "".join(f'<text x="{80+120*i}" y="138">{name}</text>' for i, name in enumerate(
        "0° 30°E 60°E 90°E 120°E 150°E 180° 150°W 120°W 90°W 60°W 30°W 0°".split()))
    axes += "".join(f'<text x="43" y="{276+120*i}">{name}</text>' for i, name in enumerate(
        "60°N 30°N 0° 30°S 60°S".split()))
    labels = "".join(f'<text x="{80+4*x}" y="{516-4*y}">{name}</text>' for name, x, y in (
        ("亞洲", 80, 57), ("非洲", 17, 19), ("澳洲", 134, -25), ("北美洲", 256, 54),
        ("南美洲", 305, -10), ("南極洲", 129, -80), ("太平洋", 198, 8),
        ("印度洋", 84, -20), ("大西洋", 333, -15)))
    sources = " ".join(i["credit"] + " " + i["source"][0] for i in meta["layers"].values())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="1600" height="1000" viewBox="0 0 1600 1000" font-family="Noto Sans CJK TC, sans-serif" fill="{ink}">
<title>{meta["title"]}｜2020–2024 年，規模 6 以上</title>
<desc>{escape(meta["projection"]+meta["selection"]+meta["method"]+meta["limit"]+sources)}</desc>
<defs>
<clipPath id="frame"><rect x="80" y="150" width="1440" height="720"/></clipPath>
<path id="land" fill-rule="evenodd" fill="{ground}" d="{land}"/>
<path id="plates" fill="none" stroke="{fault}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" d="{lines}"/>
</defs>
<rect width="1600" height="1000" fill="white"/>
<text x="80" y="62" font-size="38" font-weight="700">{meta["title"]}</text>
<text x="82" y="99" font-size="21">2020–2024 年（UTC）　規模 6 以上　共 {meta["events"]} 起地震</text>
<path d="M957 71h54" stroke="{fault}" stroke-width="3"/>
<circle cx="1227" cy="71" r="5" fill="{dot}"/>
<g font-size="21"><text x="1023" y="79">板塊界線</text><text x="1245" y="79">震央（每點一次地震）</text></g>
<g text-anchor="middle" font-size="17" fill="{label}">{axes}</g>
<g clip-path="url(#frame)">
<rect x="80" y="150" width="1440" height="720" fill="{sea}"/>
<use xlink:href="#land" transform="translate(-640 150) scale(1.44)"/>
<use xlink:href="#land" transform="translate(800 150) scale(1.44)"/>
<path d="{gridlines}" stroke="{grid}" stroke-width="0.85" stroke-dasharray="4 5" fill="none"/>
<g text-anchor="middle" font-size="20" fill="{label}">{labels}</g>
<use xlink:href="#plates" x="80" y="150"/><use xlink:href="#plates" x="1520" y="150"/>
<g id="events" fill="{dot}" stroke="white" stroke-width=".85">{dots}</g>
</g>
<rect x="80" y="150" width="1440" height="720" fill="none" stroke="{label}"/>
<text x="80" y="907" font-size="19">等距圓柱投影，中央經線 180°。震央可能重疊，圓點大小不表示規模。板塊界線僅供區域判讀，不能用來定位活動斷層。</text>
<g font-size="16" fill="{label}">
<text x="80" y="942">板塊　PB2002 · Peter Bird (2003) / Hugo Ahlenius, Nordpil via fraxen · ODC-By 1.0 · https://opendatacommons.org/licenses/by/1-0/</text>
<text x="80" y="971">地震　USGS ComCat　　陸地　Natural Earth v5.1.2 · 1:50m　　地震與陸地資料均為公眾領域</text>
<text x="1520" y="971" text-anchor="end">GeoTeachAI</text></g></svg>'''


if __name__ == "__main__":
    publish()

def tropic_files():
    """Interpolate between parallels of the equirectangular county outline."""
    import re
    base = Path('outlines/svg/tw-county.svg').read_text()
    before, grid = base.split('<g class="graticule"',1)
    grid, after = grid.split('</g>',1)
    parallels = {}
    for left,y,right,lat in re.findall(r'<path d="M([.0-9]+),([.0-9]+)H([.0-9]+)"[^>]+/><text [^>]+>([0-9]+)°N</text>',grid):
        parallels[int(lat)] = (left,float(y),right)
    left,south,right = parallels[23]
    west,north,east = parallels[24]
    if not (left==west and right==east and south>north and before.count('data-code=')==22):
        raise ValueError('檢查縣市界與經緯網')
    y = south + .44*(north-south)
    out = {}
    for suffix,ink in [('', '#ad3500'),('-bw','#111')]:
        marker = (f'<path id="tropic" d="M{left},{y:.2f}H{right}" stroke="{ink}" stroke-width="2.6" stroke-dasharray="13 6"/>'
                  f'<text x="{left}" y="{y-9:.2f}" font-size="16" fill="{ink}">北回歸線 約 23.44°N</text>')
        out['tropic'+suffix+'.svg']=before.replace('臺灣縣市界','臺灣縣市界與北回歸線')+marker+after
    return out
