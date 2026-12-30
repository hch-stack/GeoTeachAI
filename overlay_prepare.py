"""Reproject existing local snapshots for the statistical basemaps (offline, Shapely 2 + pyproj)."""
import hashlib
import json
from pathlib import Path
from pyproj import Transformer
from shapely import Polygon, LineString, union_all
from shapely.geometry import shape
from shapely.ops import linemerge

def read(name):
    return json.loads(Path(name).read_text())

def save(name, data):
    Path('overlay-'+name+'.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')

def project(crs):
    t=Transformer.from_crs(4326,crs,always_xy=True)
    def point(x,y):
        a,b=t.transform(x,y)
        return round(a),round(-b)
    return point

def lines(geom,tol):
    if geom.is_empty:return
    if geom.geom_type=='LineString':
        if geom.length>tol:
            yield [[round(x),round(y)] for x,y in geom.simplify(tol).coords]
    elif hasattr(geom,'geoms'):
        for g in geom.geoms:yield from lines(g,tol)

# Natural Earth v5.1.2 ne_10m_populated_places, public domain. Extracted from
# SHA-256 9b8e3de09048ef00dfc70357dbb9fa324493f214b5e0ae4daf1aa79a8d10116b.
# NE_ID, teaching label, expected containment (not an administrative centre), lon, lat.
PLACES_SOURCE='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_populated_places.geojson'
PLACES=[
    (1159132393, '基隆', '基隆市安樂區', 121.733282, 25.133258),
    (1159151567, '臺北', '臺北市信義區', 121.568333, 25.035833),
    (1159122805, '桃園', '桃園市桃園區', 121.311111, 24.988889),
    (1159122837, '宜蘭', '宜蘭縣宜蘭市', 121.75, 24.75),
    (1159122859, '竹北', '新竹縣竹北市', 121.011944, 24.833333),
    (1159146177, '苗栗', '苗栗縣苗栗市', 120.82, 24.57),
    (1159150461, '臺中', '臺中市北區', 120.681667, 24.152078),
    (1159132397, '南投', '南投縣南投市', 120.683333, 23.916667),
    (1159132385, '斗六', '雲林縣斗六市', 120.543889, 23.7075),
    (1159146173, '嘉義', '嘉義市西區', 120.435067, 23.475452),
    (1159149109, '臺南', '臺南市中西區', 120.200043, 23.000003),
    (1159151213, '高雄', '高雄市鼓山區', 120.266602, 22.633307),
    (1159146179, '屏東', '屏東縣屏東市', 120.481679, 22.681702),
    (1159149103, '花蓮', '花蓮縣花蓮市', 121.600009, 23.983742),
    (1159149111, '臺東', '臺東縣臺東市', 121.140037, 22.755393),
]

def taiwan():
    xy=project(3826)
    # As in workshop/nature_prepare.py, omit unrelated rivers with identical names.
    names={v['sourceKey'] for v in read('workshop/nature-sources.json')['tw_rivers'].values()}
    segments=[LineString([xy(x,y) for x,y in points]) for name,points in read('spatial/streams.json')
              if name in names and (name!='頭前溪' or 24.65<points[0][1]<24.9 and points[0][0]<121.22)
              and (name!='濁水溪' or points[0][1]>23.6)]
    supplemental=('基隆河 大漢溪 新店溪 景美溪 南崁溪 鳳山溪 中港溪 後龍溪 大肚溪 烏溪 大里溪 北港溪 朴子溪 '
                  '八掌溪 二仁溪(二層行溪) 荖濃溪 楠梓仙溪 東港溪 林邊溪 新武呂溪 知本溪 太麻里溪 木瓜溪 立霧溪(塔次基里溪) 鹿野溪').split()
    water=read('spatial/atlas.json')['streams']
    assert water['sha256']==hashlib.sha256(Path('spatial/streams.json').read_bytes()).hexdigest()
    assert not names.intersection(supplemental)
    chosen={name:[] for name in supplemental}
    for name,points in read('spatial/streams.json'):
        if name in chosen:chosen[name].append(LineString([xy(x,y) for x,y in points]))
    streams={k:list(lines(linemerge(parts),220)) for k,parts in chosen.items()}
    assert len(streams)==25 and all(streams.values())
    stations=read('api/T3903.json')
    assert hashlib.sha256(Path('api/T3903.json').read_bytes()).hexdigest()=='604fc2b7bbe932634ae656a20968ab637475e00352f869cfce6bdd241ceb3734'
    rail=[[code,name,*xy(float(x),float(y))] for name,x,y,code in stations]
    assert len(rail)==len({s[0] for s in rail})==246
    places=[[ident,name,town,*xy(lon,lat)] for ident,name,town,lon,lat in PLACES]
    save('tw',dict(epsg=3826,places=places,places_source=PLACES_SOURCE,source=water['source'][0],streams=streams,rail=rail,
                   rail_source=read('api/cards.json')['T3903']['links'][0],
                   rivers=list(lines(linemerge(segments),120)),
                   latitude=[[xy(117+i*.05,23.5) for i in range(111)]]))

def world():
    xy=project(8857)
    rivers=[LineString([xy(x,y) for x,y in line.coords]) for f in read('spatial/rivers.geojson')['features']
            if f['properties']['kind']=='River' for line in getattr(shape(f['geometry']),'geoms',[shape(f['geometry'])])]
    network=linemerge(rivers)
    groups=read('geo/continents.json')
    # Clip to the same simplified continent masks shown on the map.
    areas={k:[] for k in ['亞洲','非洲','歐洲','大洋洲','南美洲','北美洲']}
    for code,_,_,rings in read('geo/world.json'):
        area=groups.get(code)
        if area in areas:
            pieces=[Polygon(r).buffer(0) for r in rings if len(r)>=4]
            areas[area].extend(pieces)
    paths={area:list(lines(network.intersection(union_all(polygons)),5000)) for area,polygons in areas.items()}
    assert all(paths.values())
    cities={}
    codes='GBR EGY JPN AUS USA PER ZAF SGP CAN ARG CHN IND RUS FRA KEN CAN TWN IDN MEX NZL'.split()
    keys='london cairo tokyo sydney new_york lima cape_town singapore vancouver buenos_aires beijing mumbai moscow paris nairobi toronto taipei jakarta mexico_city auckland'.split()
    locations=read('workshop/world.json')['points']
    assert len(keys)==len(codes)==len(locations)
    for key,code in zip(keys,codes):
        name,x,y=locations[key]
        cities[key]=[name,code,*xy(x*.36-180,90-y*.36)]
    save('world',dict(epsg=8857,source=read('spatial/layers.json')['rivers']['source'][0],
                      places='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_populated_places.geojson',
                      rivers=paths,cities=cities,
                      latitude={str(y):[xy(-180,y),xy(180,y)] for y in [65,45,23.5,0,-23.5,-45,-65]}))

if __name__=='__main__':
    taiwan()
    world()
