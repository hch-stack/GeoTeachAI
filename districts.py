"""內政部地政司 2025-10-31 村里界合併簡化之鄉鎮圖，來源與授權見 README。"""
import sys,json,shapely as s,pyproj
from shapely.geometry import shape
from shapely.ops import transform
t=pyproj.Transformer.from_crs(3824,3826,always_xy=True).transform
d={r['properties']['name']:transform(t,shape(r['geometry'])) for r in json.load(open(sys.argv[1]))['features'] if r['properties']['name'].startswith('臺中市')}
assert len(d)==29 and all(g.is_valid for g in d.values())
a,b,c,e=s.total_bounds(list(d.values()))
z=min(840/(c-a),510/(e-b))
def point(x,y):return '%g,%g'%(round(30+z*(x-a),2),round(72+z*(e-y),2))
out={k:[''.join('M'+' '.join(point(x,y) for x,y in ring.coords)+'Z' for p in s.get_parts(g) for ring in (p.exterior,*p.interiors)),point(*g.representative_point().coords[0])] for k,g in d.items()}
json.dump(out,open('districts.json','w'),ensure_ascii=False)
