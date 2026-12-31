"""Build deterministic center and source lookups from the existing data."""
from pathlib import Path
import json

def build():
    def read(name):
        return json.loads(Path(name).read_bytes())
    centers={}
    def insert(name,pt,src):
        if name in centers:
            raise ValueError(name)
        centers[name]=dict(xy=pt,source=src)
    for point in read('workshop/nature-sources.json')['tw_ranges'].values():
        code,name=point['sourceKey'].split(' ',1)
        insert(name,point['lonlat'],'GeoNames CC BY 4.0 https://www.geonames.org/'+code+'/')
    gis=read('gis/index.json')['layers']
    for key in ('world-cities','tw-places','tw-weather','tw-rail'):
        for feature in read('gis/'+key+'.geojson')['features']:
            props=feature['properties']
            name=props['name']
            if key=='tw-places' and name in centers:continue
            if key=='tw-weather':name+='氣象站'+props['code']
            if key=='tw-rail':name+='臺鐵站'+props['code']
            insert(name,feature['geometry']['coordinates'],gis[key]['credit']+' '+gis[key]['url']+' #'+props['code'])
    Path('outlines/centers.json').write_text(json.dumps(centers,ensure_ascii=False,separators=(',',':'))+'\n')
    Path('outlines/centers.txt').write_text(''.join(f"{k} {v['xy'][0]},{v['xy'][1]}\n" for k,v in centers.items()))

if __name__=='__main__':build()
