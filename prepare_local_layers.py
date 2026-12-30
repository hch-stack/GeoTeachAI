"""Maintainer only. Run after geo/town.json or overlay-tw.json updates, using Shapely 2 and pyproj."""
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
    # Local maps use named WRA segments, not just the 25 groups legible at island scale.
    # Remove the main river selections, merge only contiguous segments with the same name.
    from overlay_prepare import project
    from shapely.ops import linemerge
    from collections import defaultdict
    source=Path('spatial/streams.json')
    assert sha256(source.read_bytes()).hexdigest()==json.loads(Path('spatial/atlas.json').read_text())['streams']['sha256']
    omit={p['sourceKey'] for p in json.loads(Path('workshop/nature-sources.json').read_text())['tw_rivers'].values()}
    xy=project(3826)
    grouped=defaultdict(list)
    for title,pts in json.loads(source.read_text()):
        if title and title not in omit:
            grouped[title].append(LineString([xy(x,y) for x,y in pts]))
    streams=[]
    for segments in grouped.values():
        merged=linemerge(segments)
        for part in getattr(merged,'geoms',[merged]):
            if part.length>40:streams.append(list(part.simplify(100).coords))
    print('local stream labels',len(grouped))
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
        for k in ['rail','places','weather']:
            row[k]=[r for r in data[k] if region.covers(Point(*r[-2:]))]
        out[name]={k:v for k,v in row.items() if v}
    assert len(out)==368
    for k in ['rail','places','weather']:
        ids=[r[0] for row in out.values() for r in row.get(k,[])]
        assert len(ids)==len(set(ids)),k
        print(k,len(ids),'of',len(data[k]))
    result=dict(town=sha256(town.read_bytes()).hexdigest(),overlay=sha256(file.read_bytes()).hexdigest(),areas=out)
    Path('local-layers.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':prepare()
