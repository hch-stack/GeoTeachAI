"""python regions.py ne_10m_admin_1_states_provinces.zip ne_10m_admin_0_countries.zip"""
import json,sys,shapefile,shapely as g,collections,hashlib
from shapely.geometry import shape
from pathlib import Path
url='https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_'
index={}
for level,file,suffix in zip(('adm1','adm0'),sys.argv[1:],('1_states_provinces','0_countries')):
 groups=collections.defaultdict(list)
 for item in shapefile.Reader(file).iterShapeRecords():
  r=item.record; code=r.adm0_a3 if level=='adm1' else r.ADM0_A3
  key=r.adm1_code if level=='adm1' else code
  geom=shape(item.shape.__geo_interface__)
  if not geom.is_valid:geom=g.make_valid(geom)
  geom=g.set_precision(geom.simplify(.005),.000001)
  assert geom.geom_type in ('MultiPolygon','Polygon') and geom.is_valid and not geom.is_empty,(code,key,geom.geom_type)
  attrs=dict(id=key,parent=code,name=r.name if level=='adm1' else r.NAME,zh=r.name_zh if level=='adm1' else r.NAME_ZH)
  if level=='adm1':attrs.update(country=r.admin,kind=r.type_en)
  groups[code].append(dict(type='Feature',properties=attrs,geometry=json.loads(g.to_geojson(geom))))
 out=Path('geo/'+level);out.mkdir(exist_ok=True)
 index[level]=dict(source=url+suffix+'.zip',sha256=hashlib.sha256(Path(file).read_bytes()).hexdigest(),areas={})
 for code,fs in sorted(groups.items()):
  f=out/(code+'.geojson')
  f.write_text(json.dumps(dict(type='FeatureCollection',features=fs),ensure_ascii=False,separators=(',',':')))
  index[level]['areas'][code]=dict(count=len(fs),name=fs[0]['properties'].get('country') or fs[0]['properties']['zh'] or fs[0]['properties']['name'],url='https://hch-stack.github.io/GeoTeachAI/'+str(f))
 print(level,len(groups),sum(map(len,groups.values())))
index['notice']='Natural Earth 1:10m · public domain · WGS84 經緯度，獨立簡化 0.005 度。代碼為 Natural Earth，不等於 ISO。邊界、層級與譯名依原圖，不適合法定界線或精密量測。相鄰圖形可能有縫隙。'
Path('api/regions.json').write_text(json.dumps(index,ensure_ascii=False))
