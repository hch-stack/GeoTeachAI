"""Standalone physical geography maps. Rebuild from checked-in grids with stdlib."""
from pathlib import Path
from itertools import groupby
from html import escape
import json, math

OUT = Path(__file__).resolve().parent/'nature42'
BECK = 'Beck et al. (2023) v3 · doi.org/10.6084/m9.figshare.21789074 · CC BY 4.0 · GeoTeachAI 裁切、重分組與製圖'
CHIRPS = 'UCSB Climate Hazards Center · CHIRPS v2.0 · Funk et al. (2015) · 公眾領域 · GeoTeachAI 裁切與分級'
NE = 'Natural Earth · 比例尺 1:50,000,000 河川與湖泊 · 公眾領域 · GeoTeachAI 選取與標註'
MAPS = {
    'africa': ('非洲及周邊氣候分區','1991–2020',BECK,
        '柯本氣候類型合併為七組。類別取決於氣溫與降水，不能直接推論當地植被。',
        '從赤道往北，沿東經 20° 附近觀察，會依序經過哪些氣候區？'),
    'australia': ('澳洲年平均降水量','1991–2020',BECK,
        '加總十二個月的多年平均降水量。粗格網會略去部分海岸、小島及山區差異。',
        '比較澳洲內陸、東岸和北岸，年平均降水量達 1,000 毫米的區域集中在哪裡？'),
    'australia2024': ('澳洲全年降水量','2024 年',CHIRPS,
        '衛星與測站整合估計。與多年平均圖的資料來源和解析度不同，不能直接逐格計算距平。',
        '在相同分級下，找出和多年平均圖都低於 250 毫米的區域。'),
    'taiwan': ('臺灣本島及周邊一月降水量','2024 年 1 月',CHIRPS,
        '衛星與測站整合估計，山區及沿海可能有偏差。單月結果無法代表歷年一月常態。',
        '比較東北部與西南部的降水分布。若要判斷是否為長期現象，還需要哪些資料？'),
    'nile': ('尼羅河主要河段與湖泊','Natural Earth 靜態圖資',NE,
        '僅繪選定河段與湖泊，補示部分湖心線。未繪流域界線，無法據此計算集水面積或流量。',
        '沿白尼羅河與青尼羅河尋找匯流位置，再追蹤主流到北方的分汊。')
}
DESCRIPTIONS = {
    'africa':'赤道附近的剛果盆地以熱帶雨林與季風氣候為主，往北可見莽原、半乾燥草原和撒哈拉沙漠。',
    'australia':'內陸多地年平均降水量低於 250 毫米，北岸與東岸部分地區達 1,000 毫米以上。',
    'australia2024':'北部和東岸部分地區全年降水達 1,500 毫米以上，內陸仍有低於 250 毫米的區域。',
    'taiwan':'這個月本島東北部有超過 160 毫米的區域，西南部平原多處低於 10 毫米。',
    'nile':'白尼羅河在西，青尼羅河在東，兩河匯流後的主流向北延伸至三角洲。'
}
SOURCES = {
    BECK:'https://doi.org/10.6084/m9.figshare.21789074.v2 https://doi.org/10.1038/s41597-023-02549-6 https://creativecommons.org/licenses/by/4.0/',
    CHIRPS:'https://www.chc.ucsb.edu/data/chirps https://doi.org/10.1038/sdata.2015.66',
    NE:'https://www.naturalearthdata.com/about/terms-of-use/'
}
# Grid bounds are cell edges. Columns west to east, rows north to south.
GRIDS = {
    'africa': (-20,-37,55,39,0.1),
    'australia': (111,-45,155,-10,0.5),
    'australia2024': (111,-45,155,-10,0.05),
    'taiwan': (119,21.5,122.25,25.5,0.05)
}
CLIMATE = ['Af、Am 熱帶雨林與季風','Aw 熱帶莽原','BW 沙漠','BS 草原（半乾燥）','Cs 溫帶夏乾','Cw、Cf 溫帶冬乾或無乾季','D、E 冷帶與寒帶']

def label(x,y,s,size=18,anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}">{escape(str(s))}</text>'

def grid(key,bw):
    west,south,east,north,step=GRIDS[key]
    rows=(OUT/(key+'.txt')).read_text().splitlines()
    nx,ny=round((east-west)/step),round((north-south)/step)
    africa=key=='africa'
    colors=('124d51 70bf8a ffe5a1 e5a153 d76a57 6099d1 624f8d' if africa else 'ffe6a1 c8dfae 77ccb8 3a9db0 315f9c 272653').split()
    if bw:
        colors=('141414 808080 e8e8e8 aeaeae 454545 606060 313131' if africa else 'eeeeee c7c7c7 9f9f9f 777777 4b4b4b 161616').split()
    limits=[10,20,40,80,160] if key=='taiwan' else [250,500,750,1000,1500]
    names=CLIMATE if africa else [f'小於 {limits[0]}']+[f'{a} 至未滿 {b}' for a,b in zip(limits,limits[1:])]+[f'{limits[-1]} 以上']
    if len(rows)!=ny or any(len(r)!=nx or set(r)-set('01234567'[:len(names)+1]) for r in rows):
        raise ValueError('格網尺寸或類別錯誤')
    paths=[[] for _ in names]
    for j,row in enumerate(rows):
        i=0
        for code,run in groupby(row):
            length=sum(1 for _ in run)
            if code!='0':
                paths[int(code)-1].append(f'M{i} {j}h{length}v1h-{length}Z')
            i+=length
    ratio=math.cos(math.radians((south+north)/2))
    dy=min(560/ny,610/(nx*ratio))
    dx=dy*ratio
    w,h=dx*nx,dy*ny
    x,y=356-w/2,365-h/2
    parts=[f'<g shape-rendering="crispEdges" transform="translate({x:.4f} {y:.4f}) scale({dx:.7f} {dy:.7f})">']
    for color,path in zip(colors,paths):
        parts.append(f'<path fill="#{color}" d="{"".join(path)}"/>')
    parts.extend(['</g>',f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#555"/>'])
    def degree(n,a,b):
        return f'{abs(n)}°'+(a if n>0 else b if n<0 else '')
    for pos,n,anchor in [(x,west,'start'),(x+w,east,'end')]:
        parts.append(label(pos,y+h+24,degree(n,'E','W'),16,anchor))
    for pos,n in [(y+12,north),(y+h,south)]:
        parts.append(label(x-6,pos,degree(n,'N','S'),14,'end'))
    if africa:
        xx=x+dx*(20-west)/step
        parts.extend([f'<path d="M{xx} {y}v{h}" stroke="#666" stroke-dasharray="2 4"/>',label(xx,y+h+24,'20°E',15,'middle')])
        yy=y+dy*north/step
        parts.extend([f'<path d="M{x} {yy}h{w}" stroke="#555" stroke-dasharray="6 4"/>',label(x-5,yy+4,'赤道',15,'end')])
    parts.append(label(702,128,'Köppen–Geiger' if africa else '降水量（毫米）',22))
    for i,(name,color) in enumerate(zip(names,colors)):
        pos=177+i*49
        parts.extend([f'<rect x="703" y="{pos-18}" width="30" height="22" fill="#{color}" stroke="#333"/>',label(745,pos,name,17)])
    parts.extend([label(703,534,f'格距 {step}° × {step}°'),label(703,568,'白色為海域或無資料',16),
                  label(703,598,'經緯網按中緯度調整，非等積',16),label(703,628,'矩形範圍包含鄰近地區',16)])
    return ''.join(parts)

def nile(bw):
    parts=[]
    blue,lake=('#111','#bbb') if bw else ('#155b98','#87d1df')
    def pos(lon,lat):
        return 337+15*(lon-32),85+15.5*(32-lat)
    for layer,ids in [('rivers',[103,104,108,119,124,125,126,165,182,183,232,298,342,362,363,419]),('lakes',[2,6,16,84,260,305])]:
        features=json.loads((OUT.parent/'spatial'/(layer+'.geojson')).read_text())['features']
        if layer=='rivers':
            for i in (9,22):
                link=features[i]
                assert link['properties']['kind']=='Lake Centerline'
                for line in link['geometry']['coordinates']:
                    d='M'+' '.join('%.2f,%.2f'%pos(*point) for point in line)
                    parts.append(f'<path d="{d}" fill="none" stroke="{blue}" stroke-dasharray="2 1" stroke-width="2"/>')
        for i in ids:
            feature=features[i]
            assert feature['properties']['id']==i and feature['properties']['kind'] in ('Lake','Reservoir','River')
            geo=feature['geometry']
            assert geo['type'] in ('Polygon','MultiLineString')
            for line in geo['coordinates']:
                d='M'+' '.join('%.2f,%.2f'%pos(*point) for point in line)
                if layer=='rivers':
                    parts.append(f'<path d="{d}" fill="none" stroke="{blue}" stroke-width="2.7"/>')
                else:
                    parts.append(f'<path d="{d}Z" fill="{lake}" stroke="{blue}"/>')
    for lon,lat,name,end in [(31.16,30.15,'三角洲分汊',230),(31.34,27.06,'尼羅河主流',450),(32.23,22.67,'納瑟湖',220),
            (33.95,17.7,'阿特巴拉河匯流處',456),(32.49,15.63,'兩河匯流處',223),
            (35.35,10.16,'青尼羅河',452),(31.12,9.43,'白尼羅河',220),
            (37.29,11.79,'塔納湖',452),(34.72,-.09,'維多利亞湖',452),(31.47,2.39,'艾伯特湖',220)]:
        x,y=pos(lon,lat)
        side=1 if end>x else -1
        parts.extend([f'<path d="M{x} {y}H{end}" stroke="#666" stroke-dasharray="3 2"/>',
                      label(end+side*7,y+5,name,17,'start' if side>0 else 'end')])
    parts.extend([label(700,176,'河網判讀',24),f'<path d="M700 220h45" stroke="{blue}" stroke-width="3"/>',
                  label(760,226,'河段'),f'<rect x="700" y="255" width="45" height="19" fill="{lake}" stroke="{blue}"/>',
                  label(760,272,'湖泊、水庫'),f'<path d="M700 310h45" stroke="{blue}" stroke-dasharray="2 1" stroke-width="2"/>',
                  label(760,316,'湖心線（選繪）'),
                  label(700,378,'線寬不代表流量或河道寬度。',17),label(700,416,'灰色虛線連接名稱與對應位置。',17),
                  label(700,454,'經緯網按中緯度調整，非等積。',16)])
    return ''.join(parts)

def render(key,bw=False):
    title,year,credit,limit,_=MAPS[key]
    body=nile(bw) if key=='nile' else grid(key,bw)
    return ''.join(['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="782" viewBox="0 0 1040 782" font-family="sans-serif" fill="#222">',
        f'<title>{title}｜{year}</title><desc>{DESCRIPTIONS[key]}{limit}</desc><metadata>{SOURCES[credit]}</metadata><rect width="1040" height="782" fill="white"/>',
        label(32,42,title+'  ｜  '+year,26),label(997,42,'北 ↑',21,'end'),body,
        '<path d="M32 692H1008" stroke="#999"/>',label(32,724,limit,17),label(32,758,credit,15),'</svg>'])

NOTES = """
<section id="sources"><h2>資料來源、改作與使用條件</h2>
<h3 id="beck">非洲氣候、澳洲多年平均降水</h3>
<p>Beck, H. E. et al. (2023).
<a href="https://doi.org/10.1038/s41597-023-02549-6">High-resolution (1 km) Köppen-Geiger maps for 1901–2099 based on constrained CMIP6 projections</a>.
Scientific Data 10, 724。採用<a href="https://doi.org/10.6084/m9.figshare.21789074.v2">資料存檔第 2 版</a>（<a href="https://www.gloh2o.org/koppen/">作者標示 V3</a>），
依<a href="https://api.datacite.org/dois/10.6084/m9.figshare.21789074">資料集 DOI 權利欄</a>採
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>。轉用時請保留作者、來源、授權及改作說明。</p>
<p>GeoTeachAI 擷取 1991_2020 目錄下的
<a href="https://ndownloader.figshare.com/files/61012822">koppen_geiger_0p1.tif（ZIP）</a>，依原圖例合併細類。
澳洲圖取<a href="https://ndownloader.figshare.com/files/61012816">ensemble_mean_0p5.nc（ZIP）</a> 的 precipitation 變數，
單位為毫米／月，每格須有十二個月的有效值才能加總。兩圖均使用歷史格網。</p>
<h3 id="chirps">臺灣與澳洲 2024 年降水</h3>
<p>UCSB Climate Hazards Center，<a href="https://www.chc.ucsb.edu/data/chirps">CHIRPS v2.0</a>，
<a href="https://doi.org/10.1038/sdata.2015.66">Funk et al. (2015)</a>，
<a href="https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY#terms-of-use">公眾領域聲明</a>。
GeoTeachAI 直接裁切並分級
<a href="https://data.chc.ucsb.edu/products/CHIRPS/v2.0/global_monthly/tifs/chirps-v2.0.2024.01.tif.gz">一月累積量原檔</a>及
<a href="https://data.chc.ucsb.edu/products/CHIRPS/v2.0/global_annual/tifs/chirps-v2.0.2024.tif">全年累積量原檔</a>。負的缺值碼保留為空白。觀察澳洲長期分布，也可參閱
<a href="https://www.bom.gov.au/climate/maps/averages/rainfall/">澳洲氣象局 1991–2020 年平均降雨圖</a>，轉用原站圖件須另查該站條款。</p>
<h3 id="earth">尼羅河水系及流域界線</h3>
<p><a href="https://www.naturalearthdata.com/about/terms-of-use/">Natural Earth 公眾領域</a>，靜態小比例尺圖資，無共同觀測年。GeoTeachAI 從
<a href="../spatial/rivers.geojson">河段檔</a>與<a href="../spatial/lakes.geojson">湖泊檔</a>選取河段、湖泊及兩段湖心線並加註中文。<a href="https://www.naturalearthdata.com/downloads/50m-physical-vectors/">原站圖層</a>的原檔網址與雜湊見
<a href="../spatial/layers.json">圖層清單</a>。缺繪或斷開不代表河道不存在或斷流。</p>
<p>若要畫流域邊界，請至<a href="https://www.hydrosheds.org/products/hydrobasins">HydroBASINS</a>
選非洲流域面，依技術文件追蹤出口及上游子流域，核對三角洲分支與流域層級。不可將現有河線外圍連成流域。下載與再散布請依 HydroSHEDS 授權及引用要求。</p>
<h3>離線重建</h3>
<p>在完整專案根目錄執行 <code>python3 nature42.py</code> 即可重繪。格網檔每列由西往東，第一列在北，0 表示海域或無資料，1 起對應圖例順序。
<a href="extract.py">原始資料擷取程式</a>另列四個來源檔案的 SHA-256，依序輸入氣候分類 ZIP、降水 ZIP、一月 GZ、全年 TIFF 可核對裁切與分級。</p></section>
"""

def page():
    links=''.join(f'<a href="#{key}">{item[0]}</a>' for key,item in MAPS.items())
    html=['''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>自然地理教學圖｜GeoTeachAI</title>
<style>
body{margin:auto;max-width:1000px;padding:1.25rem;font:17px/1.75 system-ui,sans-serif;color:#173538;background:#fafaf6}
h1,h2,h3{line-height:1.35}a{color:#006555;text-underline-offset:.21em}nav,footer{display:flex;flex-wrap:wrap;gap:.6em 1.2em}
section{padding:1rem 0 2rem;border-bottom:1px solid #b8cbc7;scroll-margin:1rem}
img{width:100%;height:auto;display:block}footer{margin-top:1rem}code{overflow-wrap:anywhere}
@media print{body{font-size:11pt;background:white}nav,footer{display:none}section{break-before:page}}
</style>
<main><a href="../index.html">返回 GeoTeachAI</a>
<h1>自然地理教學圖</h1>
<p>點圖可放大。每張圖均提供彩色與黑白 SVG，可免費下載。引用時請保留圖下方的署名與資料期間。</p>
<nav>''',links,'<a href="#sources">來源與授權</a></nav>']
    for key,(title,year,credit,limit,prompt) in MAPS.items():
        source={BECK:'beck',NE:'earth',CHIRPS:'chirps'}[credit]
        html.append(f'''<section id="{key}"><h2>{title}｜{year}</h2><p>{prompt}</p>
<a href="{key}.svg"><img src="{key}.svg" width="1040" height="782" alt="{title}，{year}。{DESCRIPTIONS[key]}"></a>
<footer><a href="{key}.svg" download>下載彩色 SVG</a>
<a href="{key}-bw.svg" download>下載黑白 SVG</a>
<a href="{key}-bw.svg">預覽黑白圖</a><a href="#{source}">來源與授權</a>''')
        if key in GRIDS:
            html.append(f'<a href="{key}.txt" download>分級格網 TXT</a>')
        html.append(f'</footer><p>{limit}</p></section>')
    return ''.join(html)+NOTES+'</main></html>'

def publish():
    for key in MAPS:
        for bw in (False,True):
            path=OUT/(key+('-bw' if bw else '')+'.svg')
            path.write_text(render(key,bw),encoding='utf-8')
    (OUT/'index.html').write_text(page(),encoding='utf-8')

if __name__=='__main__':
    publish()
