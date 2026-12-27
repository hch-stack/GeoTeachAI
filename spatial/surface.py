"""Point sampling for SoilGrids 2.0 and local 2021 ESA WorldCover windows.
Use lon,lat degrees in WGS84. Space ISRIC requests by at least 13 seconds.
WorldCover requires gdal_translate with HTTPS and GeoTIFF support.
"""
import json
import math
import os
import subprocess
from urllib.request import urlopen

DEPTHS = ['0-5cm', '5-15cm', '15-30cm']
# Source units, target units, plausible physical maximum after scaling.
UNITS = {'clay': ('g/kg', '%', 100), 'sand': ('g/kg', '%', 100),
         'phh2o': ('pH*10', '-', 14), 'soc': ('dg/kg', 'g/kg', 1000)}


def _coords(lon, lat):
    x, y = float(lon), float(lat)
    if not (-180 <= x < 180 and -90 < y < 90):
        raise ValueError('經度須在 [-180,180)，緯度須在 (-90,90)。')
    return x, y


def soil(lon, lat):
    """Single GeoJSON point. Nulls are not zeros. Never infer field measurements."""
    x, y = _coords(lon, lat)
    url = ('https://rest.isric.org/soilgrids/v2.0/properties/query?'
           f'lon={x}&lat={y}&property=clay&property=sand&property=phh2o'
           '&property=soc&depth=0-5cm&depth=5-15cm&depth=15-30cm&value=mean')
    with urlopen(url, timeout=25) as response:
        data = json.loads(response.read(131072))
    return soil_result(x,y,url,data)

def soil_result(x,y,url,data):
    geom = data['geometry']
    if (data['type'] != 'Feature' or geom['type'] != 'Point'
            or geom['coordinates'] != [x, y]):
        raise ValueError('ISRIC 回傳位置或格式不符。')
    props = {}
    for layer in data['properties']['layers']:
        key, units = layer['name'], layer['unit_measure']
        src, dst, hi = UNITS[key]
        if (key in props or units['d_factor'] != 10 or units['mapped_units'] != src
                or units['target_units'] != dst
                or [d['label'] for d in layer['depths']] != DEPTHS):
            raise ValueError('ISRIC 欄位、單位或深度改變。')
        raw = [d['values']['mean'] for d in layer['depths']]
        if any(v is not None and (type(v) not in (float, int) or not 0 <= v <= 10*hi)
               for v in raw):
            raise ValueError('ISRIC 數值異常。')
        props[key] = [None if v is None else v/10 for v in raw]
    if props.keys() != UNITS.keys() or not any(v is not None for row in props.values() for v in row):
        raise ValueError('ISRIC 缺少必要欄位或此點無資料。')
    props.update(card=f'XY{x},{y}', name=f'{x}°, {y}°', source=url, depths=DEPTHS,
                 credit='ISRIC SoilGrids 2.0 CC BY 4.0 · 模型均值換算，黏土及砂 %、水測 pH、有機碳 g/kg')
    return dict(type='Feature', geometry=geom, properties=props)


def cover(lon, lat):
    """120×120 cells, row 0 south. Window shifts at tile edges. Zero is no data."""
    x, y = _coords(lon, lat)
    w, s = math.floor(x/3)*3, math.floor(y/3)*3
    tile = f'{"N" if s >= 0 else "S"}{abs(s):02}{"E" if w >= 0 else "W"}{abs(w):03}'
    url = ('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/'
           f'ESA_WorldCover_10m_2021_v200_{tile}_Map.tif')
    i = min(max(0, round((x-w)*12000)-60), 35880)
    j = min(max(0, round((s+3-y)*12000)-60), 35880)
    env = dict(os.environ, GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',
               GDAL_HTTP_TIMEOUT='20', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
    try:
        result = subprocess.run(
            ['gdal_translate', '-q', '-srcwin', str(i), str(j), '120', '120',
             '-b', '1', '-of', 'XYZ', '/vsicurl/'+url, '/vsistdout/'],
            env=env, capture_output=True, timeout=45)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('請確認已安裝 GDAL 命令列工具及網路可用。') from exc
    lines = result.stdout.splitlines()
    if result.returncode or len(lines) != 14400:
        raise ValueError(f'WorldCover {tile} 無圖磚或讀取失敗，不可當作海洋。')
    x0, y0 = w+(i+.5)/12000, s+3-(j+119.5)/12000
    rows = [[] for _ in range(120)]
    codes = {0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100}
    for n, line in enumerate(lines):
        a, b, code = line.split()
        r, c = divmod(n, 120)
        if not (abs(float(a)-x0-c/12000) < 1e-8
                and abs(float(b)-y0-(119-r)/12000) < 1e-8 and int(code) in codes):
            raise ValueError('WorldCover 格心或類別異常。')
        rows[119-r].append(int(code))
    if not any(map(any, rows)):
        raise ValueError('WorldCover 視窗全為缺值。')
    return dict(card=f'XY{x},{y}', x0=x0, y0=y0, step=1/12000, source=url, rows=rows,
                credit='© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. CC BY 4.0 · 局部擷取並翻轉列序')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('layer', choices=['soil', 'cover'])
    cli.add_argument('longitude', type=float)
    cli.add_argument('latitude', type=float)
    args = cli.parse_args()
    try:
        item = (soil if args.layer == 'soil' else cover)(args.longitude, args.latitude)
        print(json.dumps(item, ensure_ascii=False, allow_nan=False))
    except (KeyError, TypeError, OSError, ValueError, RuntimeError) as err:
        cli.error(str(err))
