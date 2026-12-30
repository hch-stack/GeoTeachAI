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
    data={"epsg":data["epsg"],"coordinates":{'encoding': 'svg_y_down', 'to_projected_xy': [1, -1], 'unit': 'm', 'guide': 'https://hch-stack.github.io/GeoTeachAI/geo/coordinates.json'},**data}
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

# Additional non-C0 stations from the same 48901 quarterly snapshot as
# spatial/weather31.json. Retain only station ID, name and WGS84 coordinates.
# Source SHA256 c19b3aaf53a63ca65abe6673e71473ed25fc9c9ca539e0231ec71b403e8adc53.
OTHER_CWA=[
    ('466881', '新北', 121.525196, 24.959207),
    ('466900', '淡水', 121.448906, 25.164889),
    ('466910', '鞍部', 121.529731, 25.182586),
    ('466920', '臺北', 121.514853, 25.037658),
    ('466930', '竹子湖', 121.544547, 25.162078),
    ('466940', '基隆', 121.740475, 25.133314),
    ('466950', '彭佳嶼', 122.079744, 25.627975),
    ('466990', '花蓮', 121.613275, 23.975128),
    ('467050', '新屋', 121.047492, 25.006725),
    ('467080', '宜蘭', 121.756528, 24.763975),
    ('467110', '金門', 118.289281, 24.407306),
    ('467270', '田中', 120.581286, 23.873803),
    ('467280', '後龍', 120.831834, 24.648563),
    ('467290', '古坑', 120.551906, 23.633536),
    ('467300', '東吉島', 119.66762, 23.25727),
    ('467350', '澎湖', 119.563094, 23.565503),
    ('467410', '臺南', 120.20492, 22.99328),
    ('467420', '永康', 120.2367, 23.038386),
    ('467441', '高雄', 120.312516, 22.730432),
    ('467480', '嘉義', 120.432906, 23.495925),
    ('467490', '臺中', 120.684075, 24.145736),
    ('467530', '阿里山', 120.813242, 23.508208),
    ('467540', '大武', 120.90374, 22.35572),
    ('467550', '玉山', 120.95943, 23.48718),
    ('467571', '新竹', 121.01455, 24.828575),
    ('467590', '恆春', 120.746339, 22.003897),
    ('467610', '成功', 121.373428, 23.097486),
    ('467620', '蘭嶼', 121.55843, 22.0369),
    ('467650', '日月潭', 120.90805, 23.881325),
    ('467660', '臺東', 121.154586, 22.752211),
    ('467990', '馬祖', 119.923158, 26.169467),
    ('C1A630', '下盆', 121.538622, 24.771003),
    ('C1A750', '石碇服務區', 121.646242, 25.00872),
    ('C1A760', '坪林交控', 121.713442, 24.94284),
    ('C1A9N0', '四十份', 121.593283, 24.934158),
    ('C1AC50', '關渡', 121.469331, 25.133486),
    ('C1AI50', '國三N016K', 121.619664, 25.034164),
    ('C1AI60', '國一39K邊坡', 121.383836, 25.064361),
    ('C1C510', '水尾', 121.087161, 24.940081),
    ('C1D380', '新埔', 121.03834, 24.84745),
    ('C1D400', '鳥嘴山', 121.28387, 24.71909),
    ('C1D410', '白蘭', 121.079947, 24.579364),
    ('C1D420', '太閣南', 121.160575, 24.632808),
    ('C1D630', '飛鳳山', 121.119178, 24.766464),
    ('C1D640', '外坪(五指山)', 121.090961, 24.644447),
    ('C1E451', '象鼻', 120.940228, 24.368617),
    ('C1E461', '松安', 120.986022, 24.397972),
    ('C1E480', '鳳美', 121.034747, 24.554803),
    ('C1E511', '新開', 120.827019, 24.347703),
    ('C1E601', '南勢', 120.734842, 24.572486),
    ('C1E670', '南礦', 121.002836, 24.538278),
    ('C1E681', '南勢山', 120.923831, 24.421669),
    ('C1E691', '南湖', 120.837533, 24.40135),
    ('C1E701', '八卦', 120.927619, 24.491756),
    ('C1E711', '馬拉邦山', 120.901656, 24.367306),
    ('C1E721', '泰安', 120.968036, 24.489017),
    ('C1E770', '公館', 120.830806, 24.526914),
    ('C1E890', '國三N149K', 120.680019, 24.463414),
    ('C1E900', '國一N128K', 120.844186, 24.560997),
    ('C1F871', '上谷關', 121.018644, 24.203483),
    ('C1F891', '稍來', 121.001142, 24.265689),
    ('C1F911', '新伯公', 120.841069, 24.221361),
    ('C1F941', '雪嶺', 121.026642, 24.280586),
    ('C1F9B1', '桐林', 120.735194, 24.066172),
    ('C1F9C1', '白冷', 120.929889, 24.182844),
    ('C1F9D1', '白毛台', 120.886933, 24.158325),
    ('C1F9E1', '龍安', 120.831961, 24.1605),
    ('C1F9F1', '伯公龍', 120.849047, 24.272392),
    ('C1F9G1', '慶福山', 120.848378, 24.180853),
    ('C1F9J1', '清水林', 120.820419, 24.071242),
    ('C1F9W0', '德基', 121.190261, 24.254783),
    ('C1G691', '下水埔', 120.5676, 23.816114),
    ('C1G9D0', '國一S218K', 120.493253, 23.890641),
    ('C1H000', '翠峰', 121.205211, 24.109397),
    ('C1H840', '國三N238K', 120.707711, 23.841008),
    ('C1H900', '清流', 120.962997, 24.080775),
    ('C1H920', '長豐', 120.879897, 24.102039),
    ('C1H941', '雙冬', 120.802189, 23.967378),
    ('C1H971', '六分寮', 120.6378, 23.92507),
    ('C1H9B1', '阿眉', 120.994672, 24.1263),
    ('C1I020', '萬大', 121.132261, 23.979817),
    ('C1I030', '武界', 121.052483, 23.913225),
    ('C1I050', '丹大', 121.141147, 23.753747),
    ('C1I070', '和社', 120.888861, 23.591131),
    ('C1I101', '溪頭', 120.807647, 23.661789),
    ('C1I121', '大鞍', 120.760017, 23.678381),
    ('C1I131', '桶頭', 120.654117, 23.641944),
    ('C1I140', '卡奈托灣', 121.087872, 23.754364),
    ('C1I150', '青雲', 120.949378, 23.793361),
    ('C1I201', '中心崙', 120.712097, 23.728722),
    ('C1I220', '樟湖', 120.846983, 23.905333),
    ('C1I230', '九份二山', 120.845, 23.961944),
    ('C1I250', '鯉潭', 120.991131, 23.961922),
    ('C1I280', '埔中', 120.642594, 23.820778),
    ('C1I290', '豐丘', 120.887417, 23.668178),
    ('C1I310', '西巒', 120.883956, 23.754486),
    ('C1I320', '奧萬大', 121.178556, 23.952956),
    ('C1I330', '楓樹林', 121.076117, 23.986803),
    ('C1I340', '新興橋', 120.868728, 23.563333),
    ('C1I400', '凌霄', 121.004456, 24.018778),
    ('C1I430', '翠華', 121.224339, 24.191961),
    ('C1I440', '新高口', 120.878939, 23.478744),
    ('C1I450', '望鄉山', 120.944286, 23.594153),
    ('C1I470', '杉林溪', 120.786444, 23.639517),
    ('C1I500', '大尖山', 120.994889, 23.858572),
    ('C1I510', '線浸林道', 120.832956, 23.761508),
    ('C1I550', '國六W023K', 120.867742, 23.979067),
    ('C1K540', '口湖', 120.180517, 23.585344),
    ('C1M390', '龍美', 120.654417, 23.406728),
    ('C1M400', '菜瓜坪', 120.576103, 23.251928),
    ('C1M480', '獨立山', 120.607797, 23.537022),
    ('C1M600', '頭凍', 120.603339, 23.406364),
    ('C1M610', '石磐龍', 120.663506, 23.496606),
    ('C1M640', '十字', 120.753683, 23.492153),
    ('C1M870', '國三N285K', 120.505833, 23.550319),
    ('C1N001', '沙崙', 120.309406, 22.935472),
    ('C1O870', '大棟山', 120.52226, 23.31157),
    ('C1O921', '楠西', 120.484083, 23.183511),
    ('C1O940', '東山服務區', 120.398472, 23.286016),
    ('C1R250', '力里', 120.629228, 22.428117),
    ('C1R290', '石門山', 120.756597, 22.112611),
    ('C1R610', '西大武山', 120.7322, 22.617719),
    ('C1R630', '龍泉', 120.59091, 22.66701),
    ('C1S670', '摩天', 121.027, 23.199503),
    ('C1S820', '金峰', 120.933236, 22.590969),
    ('C1S850', '豐南', 121.262389, 23.122139),
    ('C1S860', '利嘉', 121.050528, 22.809417),
    ('C1S870', '南美山', 121.382333, 23.15025),
    ('C1S880', '壽卡', 120.858903, 22.238911),
    ('C1SA50', '利嘉林道', 121.009389, 22.82325),
    ('C1SA70', '都蘭', 121.226881, 22.87794),
    ('C1T800', '洛韶', 121.453956, 24.204558),
    ('C1T810', '慈恩', 121.388386, 24.192044),
    ('C1T830', '布洛灣', 121.57127, 24.17184),
    ('C1T920', '中興', 121.498653, 23.769503),
    ('C1T940', '大觀', 121.373133, 23.714206),
    ('C1T950', '太安', 121.370128, 23.666719),
    ('C1T970', '大農', 121.413331, 23.615233),
    ('C1T980', '龍澗', 121.411328, 24.023289),
    ('C1T990', '高寮', 121.356808, 23.394239),
    ('C1TA00', '太魯閣', 121.6236, 24.15773),
    ('C1U501', '牛鬥', 121.573656, 24.637836),
    ('C1U670', '寒溪', 121.71691, 24.634),
    ('C1U840', '東澳嶺', 121.8485, 24.5378),
    ('C1U850', '觀音海岸', 121.77856, 24.38319),
    ('C1U920', '思源', 121.347214, 24.393125),
    ('C1U930', '粉鳥林', 121.842479, 24.497088),
    ('C1V160', '達卡努瓦', 120.705319, 23.279811),
    ('C1V170', '排雲', 120.954147, 23.463619),
    ('C1V190', '南天池', 120.91176, 23.27403),
    ('C1V200', '梅山', 120.823556, 23.268447),
    ('C1V220', '小關山', 120.813603, 23.154217),
    ('C1V231', '高中', 120.716711, 23.134911),
    ('C1V300', '御油山', 120.715364, 23.001983),
    ('C1V340', '大津', 120.645986, 22.888322),
    ('C1V390', '尖山', 120.367789, 22.813153),
    ('C1V580', '溪南(特生中心)', 120.788475, 23.084972),
    ('C1V590', '新發', 120.646064, 23.057019),
    ('C1V600', '藤枝', 120.757042, 23.071961),
    ('C1V780', '多納林道', 120.737917, 22.888028),
    ('C1V830', '國三S383K', 120.426475, 22.781967),
    ('C1X040', '東原', 120.463822, 23.291597),
    ('C1Z030', '紅葉', 121.338806, 23.493119),
    ('C1Z040', '立山', 121.327375, 23.443356),
    ('C1Z110', '三棧', 121.60501, 24.11557),
    ('C1Z120', '壽豐', 121.508081, 23.870853),
    ('C1Z130', '銅門', 121.492842, 23.965694),
    ('C1Z140', '荖溪', 121.45964, 23.890575),
    ('C1Z240', '中平林道', 121.26763, 23.42115),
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
    quarter=read('spatial/weather31.json')
    assert quarter['sha256']=='c19b3aaf53a63ca65abe6673e71473ed25fc9c9ca539e0231ec71b403e8adc53'
    c0=[(s['id'],s['name'],s['lon'],s['lat']) for s in quarter['sites']]
    weather=[[code,name,*xy(lon,lat)] for code,name,lon,lat in sorted(c0+OTHER_CWA)]
    assert len(weather)==len({p[0] for p in weather})==620
    save('tw',dict(epsg=3826,weather=weather,weather_source=quarter['source'],
                   weather_sent=quarter['sent'],weather_sha256=quarter['sha256'],places=places,places_source=PLACES_SOURCE,source=water['source'][0],streams=streams,rail=rail,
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
