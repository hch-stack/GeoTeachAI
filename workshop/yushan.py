"""Build the 10 km Yushan sample. Source DEM tiles stay outside the repository."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
import contourpy
import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform

TILES = {
    'N23E120': '2a63690294d96f624e41099483dd0c02d33078afa879d41ac8c4f29ea55fae85',
    'N23E121': '7b6db635fe8b2719aa775d36eb35deb75b0195bd0fa9f1b669c5316a94b5b1ae',
}
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/skadi/N23/'
CENTER = json.loads(Path('workshop/nature-sources.json').read_text())['tw_ranges']['jade']['lonlat']
RADIUS = 10000
INTERVAL = 100


def generate(folder):
    tiles = []
    for name, digest in TILES.items():
        data = (folder / (name+'.hgt.gz')).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('DEM version mismatch: '+name)
        tiles.append(np.frombuffer(gzip.decompress(data), '>i2').reshape(3601,3601))
    if not np.array_equal(tiles[0][:,-1],tiles[1][:,0]):
        raise ValueError('DEM seams differ')
    x,y = CENTER
    # HGT rows start at the northern edge. Drop the shared column once.
    col,row = round((x-120)*3600), round((24-y)*3600)
    z = np.concatenate([tiles[0][:,:-1],tiles[1]],axis=1)[row-400:row+401,col-400:col+401]
    if z.shape!=(801,801) or z.min()<=-32768:
        raise ValueError('Invalid grid or missing elevation')
    dem = contourpy.contour_generator(x=120+np.arange(col-400,col+401)/3600,
        y=24-np.arange(row-400,row+401)/3600, z=z, line_type='Separate')
    local = f'+proj=aeqd +lat_0={y} +lon_0={x} +datum=WGS84 +units=m'
    project = Transformer.from_crs('OGC:CRS84',local,always_xy=True)
    unproject = Transformer.from_crs(local,'OGC:CRS84',always_xy=True)
    circle = Point(0,0).buffer(RADIUS,quad_segs=256)
    features=[]
    for level in range((int(z.min())//INTERVAL+1)*INTERVAL,int(z.max())+1,INTERVAL):
        lines=[]
        for line in dem.lines(level):
            projected = LineString(np.column_stack(project.transform(line[:,0],line[:,1])))
            clipped = projected.intersection(circle)
            for segment in getattr(clipped,'geoms',[clipped]):
                if segment.geom_type!='LineString' or segment.length<=0:
                    continue
                geom = transform(unproject.transform,segment.simplify(12))
                coords = [[round(lon,7),round(lat,7)] for lon,lat in geom.coords]
                if len(set(map(tuple,coords)))>=2:
                    lines.append(coords)
        if lines:
            features.append(dict(type='Feature',properties={'elev_m':level},
                                 geometry=dict(type='MultiLineString',coordinates=lines)))
    meta=dict(center=CENTER,center_source='https://www.geonames.org/1665181/',center_credit='GeoNames CC BY 4.0',
              radius_m=RADIUS,interval_m=INTERVAL,field='elev_m',grid='1 arc-second',
              operation='contourpy, WGS84 azimuthal equidistant clip, simplify 12 m',
              source=[{'url':URL+n+'.hgt.gz','sha256':h} for n,h in TILES.items()],
              credit='Mapzen Terrain Tiles (Skadi) · SRTM data courtesy of the U.S. Geological Survey',
              attribution='https://github.com/tilezen/joerd/blob/master/docs/attribution.md',
              limit='地形示意，非測量、登山導航或峰高依據。格距不代表高程精度。')
    Path('outlines/geo/yushan.geojson').write_text(json.dumps(dict(type='FeatureCollection',
        metadata=meta,features=features),ensure_ascii=False,separators=(',',':')))


if __name__=='__main__':
    generate(Path(sys.argv[1]))
