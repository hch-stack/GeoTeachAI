"""Maintainer only. Run after geo/town.json or overlay-tw.json updates, using Shapely 2."""
from pathlib import Path
from hashlib import sha256
import json
from shapely import Polygon,Point,LineString,STRtree,make_valid
from shapely.geometry import GeometryCollection

def lines(g):
    if g.is_empty:return
    if g.geom_type=='LineString' and g.length>=1:
        yield [[round(x,2),round(y,2)] for x,y in g.coords]
    for part in getattr(g,'geoms',[]):yield from lines(part)

def prepare():
    file=Path('overlay-tw.json')
    town=Path('geo/town.json')
    data=json.loads(file.read_text())
    out={}
    streams=[seg for branch in data['streams'].values() for seg in branch]
    trees={key:STRtree([LineString(r) for r in paths if len(r)>1]) for key,paths in
           [('streams',streams),('rivers',data['rivers']),('latitude',data['latitude'])]}
    for code,name,_,rings in json.loads(town.read_text()):
        region=GeometryCollection()
        for ring in rings:
            if len(ring)>=3 and all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in ring):
                region=region.symmetric_difference(make_valid(Polygon(ring)))
        assert region.area>0
        row={}
        for k,tree in trees.items():
            row[k]=[s for i in sorted(tree.query(region)) for s in lines(tree.geometries[i].intersection(region))]
        for k in ['rail','places']:
            row[k]=[r for r in data[k] if region.covers(Point(*r[-2:]))]
        out[name]={k:v for k,v in row.items() if v}
    assert len(out)==368
    for k in ['rail','places']:
        ids=[r[0] for row in out.values() for r in row.get(k,[])]
        assert len(ids)==len(set(ids)),k
        print(k,len(ids),'of',len(data[k]))
    result=dict(town=sha256(town.read_bytes()).hexdigest(),overlay=sha256(file.read_bytes()).hexdigest(),areas=out)
    Path('local-layers.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':prepare()
