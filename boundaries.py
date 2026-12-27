"""Rebuild with python boundaries.py <directory with ne50.zip, town.geojson, county.geojson>.
See README for attribution and input versions. Requires pyshp, shapely 2, pyproj.
"""
import shapefile,shapely as g,pyproj,json,sys,csv
from pathlib import Path
from shapely.geometry import shape
base=Path(sys.argv[1])
def dump(key,features,crs,tolerance):
 trans=pyproj.Transformer.from_crs('EPSG:4326' if key=='world' else 'EPSG:3824',crs,always_xy=True)
 out=[]
 for code,name,geom in features:
  geom=g.transform(geom,trans.transform,interleaved=False)
  geom=g.simplify(geom,tolerance)
  assert not geom.is_empty
  poly=max(g.get_parts(geom),key=lambda p:p.area)
  p=poly.representative_point()
  polys=[[[round(x),round(-y)] for x,y in ring.coords] for poly in g.get_parts(geom) for ring in [poly.exterior,*poly.interiors]]
  out.append([code,name,[round(p.x),round(-p.y)],polys])
 assert len(out)==len(set(r[0] for r in out))
 Path('geo/'+key+'.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
 return out
r=shapefile.Reader(str(base/'ne50.zip'))
def iso(q):
 return q.ISO_A3 if q.ISO_A3!='-99' else {'NOR':'NOR','FRA':'FRA'}.get(q.ADM0_A3,'_'+q.ADM0_A3)
world=dump('world',[(iso(o.record),o.record.NAME_ZH or o.record.NAME,shape(o.shape.__geo_interface__)) for o in r.iterShapeRecords()],8857,9000)
for k in ['town','county']:
 a=json.loads((base/(k+'.geojson')).read_text())
 dump(k,[(o['properties']['code'],o['properties']['name'],shape(o['geometry'])) for o in a['features']],3826,0)
