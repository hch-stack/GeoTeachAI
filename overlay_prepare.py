"""Reproject existing local snapshots for the statistical basemaps (offline, Shapely 2 + pyproj)."""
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

def taiwan():
    xy=project(3826)
    # As in workshop/nature_prepare.py, omit unrelated rivers with identical names.
    names={v['sourceKey'] for v in read('workshop/nature-sources.json')['tw_rivers'].values()}
    segments=[LineString([xy(x,y) for x,y in points]) for name,points in read('spatial/streams.json')
              if name in names and (name!='頭前溪' or 24.65<points[0][1]<24.9 and points[0][0]<121.22)
              and (name!='濁水溪' or points[0][1]>23.6)]
    save('tw',dict(epsg=3826,source=read('spatial/atlas.json')['streams']['source'][0],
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
