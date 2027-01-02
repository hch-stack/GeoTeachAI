"""python boundary42.py builds the catalog and both maps offline (stdlib).
Only to reimport geometry: python boundary42.py vnm_admin_boundaries.geojson.zip
with Shapely 2.2.0. The original SHA, dataset and resource are recorded below.
"""
import hashlib
import json
import math
from html import escape
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "boundary42"
SITE = "https://hch-stack.github.io/GeoTeachAI/"
BASE = SITE + "boundary42/"
DATASET = "https://data.humdata.org/dataset/cod-ab-vnm"
ARCHIVE = ("https://data.humdata.org/dataset/3cb544a9-9d04-4f54-94e2-93230efd8ceb/"
           "resource/52e5c458-419a-4955-9c5e-5dbd8812d8b3/download/vnm_admin_boundaries.geojson.zip")
SHA = "c89c3c9b41bb5718646f029849d987807cde984f45d4fa0bcc599e86b5e8c40b"
NE_SHA = "efc59726337323058f9446210adc96673179cd344e053666ee3d28cb58ba2b05"
LAW = "https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/6/202qh.signed.pdf"
LICENSE = "https://creativecommons.org/licenses/by/3.0/igo/"
NE_TERMS = "https://www.naturalearthdata.com/about/terms-of-use/"
SOURCE = "Vietnam Department of Surveying, Mapping and Geographic Information - Ministry of Agriculture and Environment"
TITLE = "Viet Nam - Subnational Administrative Boundaries"
NOTE = "依 HDX 上級代碼 VNM 選取 34 筆，排除另列的 XPI、XSI。圖示不表示主權立場，不能充作法定界線或精密量測。"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"),
                               allow_nan=False) + "\n", encoding="utf8")


def import_hdx(path):
    import shapely as g
    from shapely.geometry import mapping
    if digest(path) != SHA:
        raise ValueError("Review archive version and rights before replacing geometry")
    with ZipFile(path) as z:
        data = json.loads(z.read("vnm_admin1.geojson"))
    rows = [f for f in data["features"] if f["properties"]["adm0_pcode"] == "VNM"]
    shapes = [g.from_geojson(json.dumps(f["geometry"])) for f in rows]
    if len(rows) != 34 or not g.coverage_is_valid(shapes):
        raise ValueError("Unexpected input coverage")
    simple = g.orient_polygons(g.coverage_simplify(shapes, 0.005))
    if not g.is_valid(simple).all() or not g.coverage_is_valid(simple):
        raise ValueError("Invalid simplification")
    for f, geom in zip(rows, simple):
        p = f["properties"]
        f["geometry"] = mapping(geom)
        p = f["properties"] = {k:p[k] for k in (
            "adm1_pcode","adm1_name","adm0_pcode","version","valid_from","updated")}
        poly = max(geom.geoms, key=lambda p:p.area)
        center = g.maximum_inscribed_circle(poly, tolerance=0.001)
        p["label"] = [round(n, 5) for n in center.coords[0]]
    dump(OUT / "VNM.geojson", dict(type="FeatureCollection", title=TITLE, source=SOURCE,
        url=DATASET, license=LICENSE, changes="GeoTeachAI: VNM only, reduced attributes, coverage simplification 0.005 degrees, added label points", features=rows))


# Additional units folded into the namesake unit, Resolution 202/2025/QH15, art. 1.
MERGED = {
    "Tuyên Quang":["Hà Giang"], "Lào Cai":["Yên Bái"], "Thái Nguyên":["Bắc Kạn"],
    "Phú Thọ":["Vĩnh Phúc","Hòa Bình"], "Bắc Ninh":["Bắc Giang"], "Hưng Yên":["Thái Bình"],
    "Hải Phòng":["Hải Dương"], "Ninh Bình":["Hà Nam","Nam Định"], "Quảng Trị":["Quảng Bình"],
    "Đà Nẵng":["Quảng Nam"], "Quảng Ngãi":["Kon Tum"], "Gia Lai":["Bình Định"],
    "Khánh Hòa":["Ninh Thuận"], "Lâm Đồng":["Đắk Nông","Bình Thuận"], "Đắk Lắk":["Phú Yên"],
    "Hồ Chí Minh":["Bình Dương","Bà Rịa - Vũng Tàu"], "Đồng Nai":["Bình Phước"],
    "Tây Ninh":["Long An"], "Cần Thơ":["Sóc Trăng","Hậu Giang"], "Vĩnh Long":["Bến Tre","Trà Vinh"],
    "Đồng Tháp":["Tiền Giang"], "Cà Mau":["Bạc Liêu"], "An Giang":["Kiên Giang"],
}
CITIES = {"Hà Nội","Huế","Hải Phòng","Đà Nẵng","Hồ Chí Minh","Cần Thơ"}
ZH = """高平 奠邊 河內 河靜 萊州 諒山 乂安 廣寧 山羅 清化 順化 安江 北寧 金甌 芹苴 峴港
多樂 同奈 同塔 嘉萊 海防 興安 慶和 林同 老街 寧平 富壽 廣義 廣治 西寧 太原 胡志明 宣光 永隆""".split()


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def units(features):
    result = []
    for i, f in enumerate(features):
        p = f["properties"]
        name = p["adm1_name"].removeprefix("TP. ")
        result.append(dict(pcode=p["adm1_pcode"], name=name, city=name in CITIES,
            zh=ZH[i] + ("市" if name in CITIES else "省"), before=[name]+MERGED.get(name, [])))
    return result


def colors(features):
    # Touching polygons share vertices after coverage simplification.
    vertices = [{tuple(v) for poly in f["geometry"]["coordinates"] for ring in poly for v in ring}
                for f in features]
    edges = [{j for j,w in enumerate(vertices) if i!=j and not v.isdisjoint(w)}
             for i,v in enumerate(vertices)]
    assigned = {}
    def neighbors(i):
        return {assigned[j] for j in edges[i] if j in assigned}
    while len(assigned) < len(edges):
        i = max((i for i in range(len(edges)) if i not in assigned),
                key=lambda i:(len(neighbors(i)),len(edges[i])))
        assigned[i] = min(set(range(6))-neighbors(i))
    return assigned


def svg(features, rows, bw, blank=False):
    ink, dark = ("#000","#000") if bw else ("#123740","#065e5a")
    palette = ["#b6ded1","#ffda92","#b8d9f4","#f2bcae","#d8cced","#d2e29b"]
    color = colors(features)
    def xy(x,y):
        return 45+(x-102)*70*math.cos(math.radians(16)), 165+(23.5-y)*70
    def path(f):
        return "".join("M"+" ".join("%.2f,%.2f"%xy(*pt) for pt in ring)+"Z"
                       for poly in f["geometry"]["coordinates"] for ring in poly)
    a = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1070 1430" width="1070" height="1430" font-family="Arial,Noto Sans CJK TC,sans-serif" fill="{ink}">',
         '<title>越南 34 個省級行政區｜2025 年改制後</title><rect width="1070" height="1430" fill="white"/>']
    def label(x,y,s,size=19,attrs=""):
        a.append(f'<text x="{x}" y="{y}" font-size="{size}" {attrs}>{escape(s)}</text>')
    if blank:
        a[0]=a[0].replace('1070','620')
        a[1]=a[1].replace('1070','620')
        label(34,64,'省級行政區界線　·　2025 年 7 月改制後　·　北方朝上',20)
        for i,f in enumerate(features):
            fill='white' if bw else palette[color[i]]
            a.append(f'<path id="{rows[i]["pcode"]}" d="{path(f)}" fill="{fill}" stroke="{ink}" stroke-width="1.2" stroke-linejoin="round" fill-rule="evenodd"/>')
        for i,credit in enumerate([NOTE, 'GeoTeachAI 編繪 · 界線概化 · 非官方製圖 · HDX COD-AB v01',
                                    SOURCE, TITLE, DATASET, 'CC BY 3.0 IGO  '+LICENSE]):
            label(18,1270+i*25,credit,12,'textLength="580" lengthAdjust="spacingAndGlyphs"' if len(credit)>50 else '')
        return "\n".join(a+['</svg>'])+"\n"
    label(42,66,"越南 34 個省級行政區",42,'font-weight="bold"')
    label(42,110,"2025 年 7 月新政府開始運作　／　28 省、6 直轄市　／　HDX 2026-02-18",23)
    label(42,142,"北方朝上　·　編號依 HDX 代碼排序　·　"+("黑白列印版" if bw else "色彩僅區分相鄰區域"))
    a.append(f'<path d="M605 163V1232 M40 1255H1030" fill="none" stroke="{dark}"/>')
    for i,f in enumerate(features):
        fill = "white" if bw else palette[color[i]]
        a.append(f'<path id="{rows[i]["pcode"]}" d="{path(f)}" fill="{fill}" stroke="{ink}" stroke-width="1.2" stroke-linejoin="round" fill-rule="evenodd"/>')
    for i,(f,r) in enumerate(zip(features,rows)):
        x,y = xy(*f["properties"]["label"])
        label(round(x),round(y)+5,str(i+1),16,'text-anchor="middle" stroke="white" stroke-width="3" paint-order="stroke" font-weight="bold"')
        y = 188+31*i
        label(638,y,"%02d"%(i+1),19,f'fill="{dark}" font-weight="bold"')
        label(688,y,r["zh"],20)
        label(814,y,r["name"],20)
    label(40,1290,NOTE,17)
    label(40,1319,"GeoTeachAI 編繪　·　等距圓柱投影（標準緯線 16°N）　·　共邊簡化 0.005°　·　非官方製圖",17)
    label(40,1348,SOURCE,16)
    label(40,1376,TITLE+" · HDX COD-AB v01 · "+DATASET,16)
    label(40,1403,"CC BY 3.0 IGO  "+LICENSE,16)
    return "\n".join(a+['</svg>'])+"\n"


# These are pointers for checking a particular statistical vintage, not
# additional geometry or a grant of redistribution rights.
CHECK = {
    "USA":("Census TIGER/Line 各年界線","https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html"),
    "JPN":("國土交通省 N03 行政區域","https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-v3_1.html"),
    "FRA":("INSEE 地理代碼","https://www.insee.fr/fr/information/2560452"),
    "GBR":("ONS 地理資料入口","https://geoportal.statistics.gov.uk/"),
    "IDN":("BPS 統計局","https://www.bps.go.id/id"),
    "DEU":("BKG 測繪局","https://bkg.bund.de/"),
    "TWN":("內政部村里界","https://data.gov.tw/dataset/130549"),
    "VNM":("國會改制決議",LAW),
}

EXTRA = {
    "ALD":"奧蘭群島", "ATC":"阿什莫爾和卡捷群島", "BJN":"巴霍努埃沃淺灘",
    "BRI":"巴西島", "BRT":"比爾泰維勒", "CLP":"克利珀頓島", "CNM":"賽普勒斯聯合國緩衝區",
    "CSI":"珊瑚海群島", "CYN":"北賽普勒斯", "ESB":"德凱利亞基地區", "KAB":"拜科努爾太空發射場",
    "KAS":"錫亞琴冰川", "PGA":"南沙群島", "SCR":"黃岩島", "SDS":"南蘇丹", "SER":"塞拉尼拉淺灘",
    "SOL":"索馬利蘭", "UMI":"美國本土外小島嶼", "USG":"關塔那摩灣海軍基地", "WSB":"阿克羅蒂里基地區",
}

WARN = {
    "PGA":"原始中英譯名不符。依 Spratly Is. 列為南沙群島，不表示主權立場。",
    "VNM":"63 筆為舊版圖形，含區域名及舊稱。改制後請用 HDX 34 筆，舊統計也須先核對名稱與界線。",
    "IDN":"這份圖只有 33 筆。印尼增設省份後，不能依舊省名直接配對。",
    "TWN":"此版 21 筆不能對接臺灣 22 縣市統計。請用內政部村里界衍生的 22 縣市圖。",
    "FRA":"含省級分區，不能當成法國大區。",
    "GBR":"含地方行政單位，不能當成四個構成國。",
    "USA":"含哥倫比亞特區，不能全部稱為州。",
    "JPN":"47 筆與都道府縣數量相符，仍須比對地方公共團體代碼。",
    "PSX":"含 Gaza Strip 與 West Bank，請查閱兩筆原圖屬性。",
}


def catalog(rows):
    meta = load(ROOT/"api/regions.json")
    names = load(ROOT/"geo/world-tw.json")
    names.update(EXTRA)
    ne = meta["adm1"]
    if ne["sha256"] != NE_SHA:
        raise ValueError("Review Natural Earth version before publishing")
    areas = {}
    for code, country in sorted(meta["adm0"]["areas"].items()):
        if code not in ne["areas"]:
            en = load(ROOT/"geo/adm0"/(code+".geojson"))["features"][0]["properties"]["name"]
            areas[code] = dict(zh=names.get(code,country["name"]), name=en, count=0, status="no_adm1",
                               warning="只有外框，不能作為內部分區。")
            continue
        entry = ne["areas"][code]
        path = ROOT/"geo/adm1"/(code+".geojson")
        props = [f["properties"] for f in load(path)["features"]]
        if len(props)!=entry["count"] or any(p["parent"]!=code for p in props):
            raise ValueError(code)
        areas[code] = dict(zh=names.get(code,country["name"]), name="Palestine" if code=="PSX" else entry["name"],
            count=len(props), status="pre_reform" if code=="VNM" else "reference_only",
            sha256=digest(path), url=entry["url"], effective_date=None,
            warning=WARN.get(code,"僅一筆，無法呈現內部分區。" if len(props)==1 else "現行層級與年度待核。"),
            units=[{k:p[k] for k in ("id","name","zh","kind")} for p in props])
    for code,(label,url) in CHECK.items():
        areas[code]["verify"] = dict(label=label, url=url)
    areas["TWN"]["county"] = load(ROOT/"gis/index.json")["layers"]["county"]
    return dict(guide="先以 Natural Earth 上級代碼查 areas。查越南改制後請直接用 VNM_2025。版本號不代表法定界線日期，禁止以國界、點位、同名或相同筆數代替所需界線。",
        natural_earth=dict(version="5.1.1", source=ne["source"], sha256=NE_SHA,
            terms=NE_TERMS, notice=meta["notice"], units_language="原圖名稱與譯名，未統一繁簡"),
        areas=areas,
        VNM_2025=dict(status="post_reform", law=LAW, resolution="202/2025/QH15",
            adopted="2025-06-12", administration_start="2025-07-01",
            before_count=63, count=34, provinces=28, municipalities=6, units=rows,
            join="adm1_pcode", crs="OGC:CRS84", source=SOURCE, title=TITLE,
            dataset=DATASET, archive=ARCHIVE, archive_sha256=SHA, license="CC BY 3.0 IGO",
            terms=LICENSE, valid_from="2026-02-18", updated="2026-12-18", version="COD-AB v01",
            changes="GeoTeachAI 篩選 VNM、精簡欄位、共邊簡化 0.005°、增加圖號定位點與製圖。", note=NOTE,
            url=BASE+"VNM.geojson", sha256=digest(OUT/"VNM.geojson"),
            blank=BASE+"outline.svg", blank_bw=BASE+"outline-bw.svg", svg=BASE+"VNM.svg", bw=BASE+"VNM-bw.svg"))


def page(data):
    v = data["VNM_2025"]
    merger = "".join(f'<tr><td>{i:02d}　{r["zh"]}</td><td>{r["name"]}</td><td>{"、".join(r["before"])}</td></tr>'
                     for i,r in enumerate(v["units"],1))
    areas = []
    for code,a in data["areas"].items():
        link = f'<a href="../geo/adm1/{code}.geojson">{a["count"]} 筆</a>' if a["count"] else "無"
        if code=="VNM":
            link += '（舊圖）<br><a href="#vnm">新版 34 筆</a>'
        if code=="TWN":
            link += '<br><a href="../gis/county.geojson">22 縣市（2025-10-31）</a>'
        if code in CHECK:
            label,url = CHECK[code]
            link += f'<br><a href="{url}">{escape(label)}</a>'
        areas.append(f'<tr id="{code}"><td>{code}</td><td>{escape(a["zh"])}<br>{escape(a["name"])}</td><td>{link}</td><td>{a["warning"]}</td></tr>')
    return f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>各國第一級行政區界線與版本｜GeoTeachAI</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;padding:1.4rem;max-width:1050px;background:#f6f8f5;color:#193943;font:17px/1.7 system-ui,sans-serif}}
nav,.links{{display:flex;flex-wrap:wrap;gap:1.1rem}}a{{color:#00655f;text-underline-offset:4px}}h1{{font-size:clamp(1.8rem,4vw,2.6rem);line-height:1.3}}
section{{border-top:2px solid #0d6e61;margin-top:2rem}}.lead{{display:grid;grid-template-columns:1fr 38%;align-items:center;gap:1.4rem;margin-top:1rem}}
img{{width:100%;border:1px solid #bacfc6}}.links a{{background:#095b54;color:white;padding:.5rem .9rem;border-radius:6px;text-decoration:none}}
summary{{cursor:pointer;color:#005850;font-weight:bold}}table{{width:100%;border-collapse:collapse;background:white;margin:1rem 0;font-size:1rem}}
th,td{{padding:.65rem;text-align:left;border-bottom:1px solid #d1e2da;overflow-wrap:anywhere}}th{{background:#dcf0e6}}
input{{padding:.55rem;font:inherit;width:min(100%,24rem)}}tr:target{{background:#fff1bd}}small{{display:block;margin:1em 0}}
@media(max-width:650px){{#count{{display:block}}body{{padding:.9rem;overflow-wrap:anywhere}}table{{table-layout:fixed}}h1{{font-size:clamp(1.15rem,6.2vw,1.7rem)}}.lead{{display:block}}img{{margin-top:.8rem}}th,td{{padding:.32rem;font-size:.88rem}}}}
</style></head><body><nav><a href="../index.html">GeoTeachAI</a><a href="#world">查各國分區</a><a href="https://hch-stack.github.io/GeoTeachAI/gallery/country.txt">國別短卡與界線</a><a href="../gis/index.html">臺灣界線</a><a href="index.json">AI 目錄 JSON</a></nav>
<main><h1>各國第一級行政區界線與版本</h1>
<p>各國外框及一級界線分列。<a href="https://hch-stack.github.io/GeoTeachAI/gallery/item/map-JPN.json">日本短卡範例</a>中的 JPN 可換成目錄三碼，admin1 附可用的參考界線、版本及限制。</p>
<p>先確定統計年份和行政層級，再選界線。國界只能畫外框，城市點位不能還原省界。同一個地名在合併前後，涵蓋的範圍也可能不同。</p>
<section id="vnm"><div class="lead"><div>
<h2>越南從 63 區改為 34 區</h2>
<p>越南國會於 2025 年 6 月 12 日通過<a href="{LAW}">第 202/2025/QH15 號決議</a>，當日生效。新地方政府於 7 月 1 日運作。52 個原單位併成 23 個，另 11 個維持原區劃，共 28 省、6 直轄市。</p>
<p class="links"><a href="outline.svg">空白圖</a><a href="outline-bw.svg">黑白空白圖</a></p>
<p>對照用　<a href="VNM.svg">彩色圖</a>　<a href="VNM-bw.svg">黑白圖</a>　<a href="VNM.geojson">GeoJSON</a></p>
<p>舊胡志明市、平陽省和巴地頭頓省合併為新胡志明市。比較人口時，先加總同一時點的三地人口。人口比例須分別加總分子與分母，再相除。</p>
<details><summary>展開 63 → 34 區名稱對照</summary>
<p>按國會決議第一條整理。中文為教學譯名。圖號依 HDX 排序，接合地圖請用 adm1_pcode，勿把圖號當成官方行政代碼。</p>
<table><thead><tr><th>圖號與譯名</th><th>改制後</th><th>改制前</th></tr></thead><tbody>{merger}</tbody></table></details>
</div><a href="VNM.svg"><img src="VNM.svg" alt="越南改制後 34 區彩色圖，按圖放大"></a></div>
<small>圖資取自 {SOURCE}，<a href="{DATASET}">{TITLE}</a>，HDX COD-AB v01，<a href="{LICENSE}">CC BY 3.0 IGO</a>。圖層適用日 2026-02-18，檔內更新日 2026-12-18。{v["changes"]}{NOTE}</small>
</section>
<section id="world"><h2>查各國與地區的分區參考圖</h2>
<p>Natural Earth 5.1.1 的 ADM1 圖層共有 251 組、4,596 筆，另有 7 組只有外框。點選筆數下載 GeoJSON。各地官方查核連結可比對年度與代碼，下載及再利用須另查個別條款。越南舊圖中的「Đông Nam Bộ」等區域名無法直接和省名對應，請另查當年省界。</p>
<p><a href="{data["natural_earth"]["source"]}">原始圖資</a>　<a href="{NE_TERMS}">公眾領域條款</a>　<a href="../atlas.html">各地外框</a></p>
<small>比例尺 1:10,000,000，WGS84 經度、緯度，各圖形獨立簡化 0.005°，共邊可能有縫。代碼依原圖，與 ISO 或統計代碼可能不同。版本號不代表各地法定界線日期。</small>
<label for="q">輸入國名或代碼　</label><input id="q" type="search" placeholder="如 日本、Japan、JPN"><span id="count" aria-live="polite"></span>
<table><thead><tr><th>代碼</th><th>國家或地區</th><th>圖形</th><th>使用限制</th></tr></thead><tbody id="areas">{"".join(areas)}</tbody></table>
</section></main><script>
const field=document.getElementById('q'), entries=document.querySelectorAll('#areas tr');
function search(){{
 let n=0;
 const q=field.value.trim().toLowerCase().replaceAll('台','臺');
 for(const entry of entries){{
  entry.hidden=!(entry.cells[0].textContent+' '+entry.cells[1].textContent).toLowerCase().includes(q);
  if(!entry.hidden)n++;
 }}
 document.getElementById('count').textContent='　'+n+' 組';
}}
field.addEventListener('input',search);search();
</script></body></html>"""


def publish():
    path = OUT/"VNM.geojson"
    if digest(path) != "8b8f5519605dcd23f276d44fb5a3cafa8ba4939dd4845e5c4562e49dca27aa42":
        raise ValueError("Review geometry and names against Resolution 202/2025/QH15")
    features = load(path)["features"]
    rows = units(features)
    data = catalog(rows)
    for filename,bw in [("VNM.svg",False),("VNM-bw.svg",True)]:
        (OUT/filename).write_text(svg(features, rows, bw), encoding="utf8")
    for name,bw in [('outline.svg',False),('outline-bw.svg',True)]:
        (OUT/name).write_text(svg(features,rows,bw,blank=True),encoding='utf8')
    dump(OUT/"index.json", data)
    (OUT/"index.html").write_text(page(data), encoding="utf8")


if __name__ == "__main__":
    import sys
    if len(sys.argv)>1:
        import_hdx(Path(sys.argv[1]))
    publish()
