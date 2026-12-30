"""Publish small, static GIS entry points without modifying legacy rendering files."""
import csv
import hashlib
from html import escape
import json
from pathlib import Path

SITE = 'https://hch-stack.github.io/GeoTeachAI/'
ROOT = Path('gis')


def load(path):
    return json.loads(Path(path).read_bytes())


def anchor(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def data_link(path, label):
    return anchor(SITE+path,label)


def locations():
    # Test every candidate polygon and all its holes. Never guess the nearest town.
    rings = []
    for item in load('gis/town.geojson')['features']:
        g = item['geometry']
        for polygon in g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]:
            x,y = zip(*polygon[0])
            rings.append((min(x),max(x),min(y),max(y),item['properties'],polygon))
    def inside(x,y,ring):
        return sum((b>y)!=(d>y) and x < a+(c-a)*(y-b)/(d-b)
                   for (a,b),(c,d) in zip(ring,ring[1:]))%2
    table = []
    for point in load('gis/tw-weather.geojson')['features']:
        x,y = point['geometry']['coordinates']
        matches = [props for left,right,bottom,top,props,poly in rings
                   if left<=x<=right and bottom<=y<=top and
                   sum(inside(x,y,r) for r in poly)%2]
        hit = matches[0] if len(matches)==1 else {}
        info = point['properties']
        table.append([info['code'],info['name'],x,y,hit.get('code',''),hit.get('name','')])
    return table


def compact():
    # Surface a complete station prefix in short HTML readers that skip navigation.
    links = ' · '.join(data_link('gis/'+path,label) for path,label in [
        ('index.html','全站點與來源'),('tw-weather.geojson','測站'),('town.geojson','鄉鎮界線'),
        ('county.geojson','縣市界線'),('tw-rivers.geojson','河川'),('stations.csv','經緯度 CSV')])
    subset = '\n'.join('|'.join(map(str,r[:4]+r[5:])) for r in locations() if r[0].startswith('46'))
    return ('<details><summary>測站與界線下載（WGS84）</summary>GeoJSON 依經度、緯度排列，不翻轉 Y。'+links+
            '<p>46 開頭測站｜站號、站名、經度、緯度、套疊鄉鎮</p><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+escape(subset)+'</pre></details>')


def publish():
    rows = locations()
    with (ROOT/'stations.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['code','name','lon','lat','town_code','town_name'])
        w.writerows(rows)
    tw,world = load('overlay-tw.json'),load('overlay-world.json')
    layers = {}
    def add(key,label,src,credit,note):
        path = ROOT/(key+'.geojson')
        raw = path.read_bytes()
        items = json.loads(raw)['features']
        layers[key] = dict(title=label,url=SITE+path.as_posix(),features=len(items),
                          fields=list(items[0]['properties']),source=src,credit=credit,
                          limit=note,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
    for key,label in [('town','臺灣鄉鎮市區'),('county','臺灣縣市')]:
        add(key,label,'https://data.gov.tw/dataset/130549','內政部地政司，2025-10-31 村里界衍生，政府資料開放授權條款第 1 版','依代碼連結，保留前導零。離島計入，非地籍用途。')
    ne = 'Natural Earth，公眾領域'
    add('world','世界國家與地區','https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_countries.zip',ne+' 1:50m v5.1.1','含非標準代碼。不可將所有區域視為主權國家。')
    add('tw-weather','臺灣氣象站',tw['weather_source'],'中央氣象署','站點位置不代表觀測時段或目前是否營運。')
    for key,label in [('tw-rivers','臺灣主要河段'),('tw-streams','臺灣補充河段')]:
        add(key,label,tw['source'],'經濟部水利署，政府資料開放授權條款第 1 版','選錄河段，線段數不是河川數，不能推論流向。')
    add('tw-rail','臺鐵車站',tw['rail_source'],'臺灣鐵路公司','站點不代表營運狀態或路線。')
    add('tw-places','臺灣城鎮參考點',tw['places_source'],ne,'僅選錄部分城鎮，非行政中心。')
    add('world-cities','世界城市參考點',world['places'],ne,'選錄城市，非完整名錄。')
    add('world-rivers','世界河段與湖心線',world['source'],ne,'概略位置，非完整河網。')
    for key,label in [('tw-latitude','臺灣參考緯線'),('world-latitude','世界參考緯線')]:
        add(key,label,SITE+'gis_overlays.py','GeoTeachAI 參考線','僅供定位。')
    catalog=dict(crs='OGC:CRS84',order=['longitude','latitude'],units='degrees',
                 rule='WGS84，先經度再緯度。直接使用，不翻轉 Y。量距或算面積先選合適投影或測地方法。代碼讀作字串。',
                 station_csv=SITE+'gis/stations.csv',station_join='依本站鄉鎮界線做點落區，空白表示未唯一配對，不用最近地區補值。',
                 old_svg=SITE+'geo/coordinates.json',layers=layers,
                 additional_geojson={k:{**r,'url':SITE+'spatial/'+r['file']} for k,r in load('spatial/layers.json').items() if r['file'].endswith('.geojson')},
                 grid_metadata=SITE+'spatial/layers.json',rank=SITE+'rank/index.json')
    (ROOT/'index.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
    links = ['WGS84 GeoJSON [經度,緯度]，不翻轉 Y。先確認涵蓋範圍及來源 '+SITE+'gis/index.json',
             '測站經緯度與套疊鄉鎮 '+catalog['station_csv']]
    links += [r['title']+' '+r['url'] for r in [*layers.values(), *catalog['additional_geojson'].values()]]
    (ROOT/'start.txt').write_text('\n'.join(links)+'\n')
    def row(r,count):
        return '<li>'+anchor(r['url'],r['title'])+f' <small>{count:,} 筆</small></li>'
    main = ''.join(row(r,r['features']) for r in layers.values())
    extra = ''.join(row(r,r['count']) for r in catalog['additional_geojson'].values())
    selected = next(r for r in rows if r[0]=='466920')
    text = f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>下載地理圖層｜GeoTeachAI</title>
<link rel="stylesheet" href="gis.css">
<main><nav>{data_link('','← GeoTeachAI')} · {data_link('rank/index.html','查統計排名')} · {data_link('gis/index.json','AI 目錄與來源')}</nav>
<h1>下載地理圖層</h1>
<p>在 QGIS 或 Python 直接打開 GeoJSON。WGS84 座標由經度、緯度排列，不需翻轉 Y。</p>
<section><h2>測站在哪裡？</h2>
<p>{data_link('gis/stations.csv','測站經緯度與鄉鎮對照 CSV')} · {data_link('gis/tw-weather.geojson','測站 GeoJSON')} · {anchor(tw['weather_source'],'氣象署來源')}</p>
<p>臺北站 {selected[0]}　東經 {selected[2]}°，北緯 {selected[3]}°，落在{selected[5]}。行政區由點位與本站界線套疊，{len(rows)} 站中 {sum(bool(r[-1]) for r in rows)} 站配對，空白請另查。站號及區碼請保留前導零。</p></section>
<h2>界線、河川與定位圖層</h2><ul>{main}</ul>
<details><summary>查測站所在鄉鎮（站號、站名、經度、緯度、區碼、鄉鎮）</summary>
<pre>{escape(chr(10).join(' | '.join(map(str,r)) for r in rows))}</pre></details>
<h2>自然地理與觀測資料</h2><ul>{extra}</ul>
<p>部分資料僅涵蓋樣點或選錄河段。請先核對{data_link('gis/index.json','來源、期間與限制')}，量距或計算面積請選合適投影。</p>
<details><summary>使用 Python 或舊版製圖檔</summary>
<pre>import geopandas as gpd
url = "{SITE}gis/"
town = gpd.read_file(url + "town.geojson")
stations = gpd.read_file(url + "tw-weather.geojson")
print(stations.sjoin(town, how="left", predicate="within"))</pre>
<p>舊版 SVG 的公尺座標才需要轉換。{data_link('geo/coordinates.html','查看舊檔規則')}</p></details>
</main></html>'''
    (ROOT/'index.html').write_text(text)

if __name__=='__main__':
    publish()
