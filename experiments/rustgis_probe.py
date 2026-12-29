"""Optional local test only. Python 3.12+, rustgis==0.14.0 geographiclib==2.2."""
import re
from pathlib import Path
from time import perf_counter
import rustgis
from geographiclib.geodesic import Geodesic

def main():
    stations = {}
    for p in sorted(Path('answers').glob('WX-*.txt')):
        lat,lon = map(float,re.search(r'緯度 ([-.0-9]+) 經度 ([-.0-9]+)',p.read_text()).groups())
        stations[p.stem]=(lon,lat)
    assert len(stations)==27
    s=rustgis.Session()
    features=[dict(type='Feature',properties=dict(code=k),geometry=dict(type='Point',coordinates=list(v))) for k,v in stations.items()]
    s.add_geojson(dict(type='FeatureCollection',features=features),name='stations')
    for km in (1,10,50):
        start=perf_counter()
        layer=s.run_tool('buffer',input=s['stations'],distance=km)
        result=layer.to_geojson()['features']
        elapsed=perf_counter()-start
        assert {f['properties']['code'] for f in result}==set(stations) and len(result)==len(stations)
        errors=[]
        for f in result:
            lon,lat=stations[f['properties']['code']]
            assert f['geometry']['type']=='Polygon'
            ring=f['geometry']['coordinates'][0]
            assert ring[0]==ring[-1] and len(ring)>3
            for x,y in ring[:-1]:
                m=Geodesic.WGS84.Inverse(lat,lon,y,x)['s12']
                errors.append(abs(m-km*1000))
        print(f'{km} km, {len(result)} rings, {len(errors)} vertices, max error {max(errors):.6f} m, elapsed {elapsed:.4f} s')
        assert max(errors)<km*10, 'vertex error exceeds 1%'
if __name__=='__main__':
    main()
