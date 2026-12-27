"""Bounded, on-demand ETOPO 2022 subsets. Python 3.9+, no external dependencies."""
import argparse
import json
import math
from pathlib import Path
from urllib.request import urlopen

BASE = ('https://www.ngdc.noaa.gov/thredds/dodsC/global/ETOPO2022/60s/'
        '60s_surface_elev_netcdf/ETOPO_2022_v1_60s_N90W180_surface.nc')
LIMIT = 120000
MAX_BYTES = 4_000_000
CREDIT = 'NOAA NCEI · ETOPO 2022 60 角秒地表高程 · https://doi.org/10.25921/fd45-gt74'
NOTE = ('高程相對 EGM2008，含海底，單位公尺。取格心抽樣，非區域平均。'
        '負數不等於水域，null 表示缺值。格網無法判斷單棟建築、精密坡度或淹水。'
        '跨換日線時經度可大於 180，向東連續排列。')
WIDTH = 21600


def number(v):
    return type(v) in (float, int) and math.isfinite(v)


def extent(bbox, point):
    if len(bbox) != 4 or not all(map(number, bbox)):
        raise ValueError('需要四個有限經緯度值')
    w, s, e, n = bbox
    if not (-180 <= w <= 180 and -180 <= e <= 180 and -90 <= s <= n <= 90):
        raise ValueError('經度應在 ±180、緯度在 ±90，南界不大於北界')
    if point:
        if w != e or s != n:
            raise ValueError('單點範圍不一致')
        i = min(WIDTH-1, math.floor(round((w+180)*60, 8)))
        j = min(10799, math.floor(round((s+90)*60, 8)))
        return i, i+1, j, j+1
    if s == n or w == e or (w == 180 and e == -180):
        raise ValueError('範圍必須有面積。單點請用 --point')
    # Every 1-minute source cell touching the interior is eligible.
    return (math.floor(round((w+180)*60, 8)),
            math.ceil(round((e+180)*60, 8)) + (WIDTH if e < w else 0),
            math.floor(round((s+90)*60, 8)), math.ceil(round((n+90)*60, 8)))


def axis(low, high, stride):
    # Center the sampled sequence in the requested cells.
    return range(low + (high-low-1) % stride // 2, high, stride)


def plan(bbox, step=None, point=False):
    left, right, bottom, top = extent(bbox, point)
    if right <= left or top <= bottom:
        raise ValueError('查詢範圍太小，請指定單點')
    if step is not None and (type(step) != int or not 1 <= step <= 10800 or (point and step != 1)):
        raise ValueError('抽樣間距須為 1 至 10800 整數角分，單點固定為 1')
    stride = step or 1
    while True:
        xs, ys = axis(left, right, stride), axis(bottom, top, stride)
        if len(xs)*len(ys) <= LIMIT:
            break
        if step:
            raise ValueError('超過 120000 格。縮小範圍或省略 --step 使用自動抽樣')
        stride += 1
    cut = min(len(xs), max(0, (WIDTH-xs.start+stride-1)//stride))
    parts = [p for p in (xs[:cut], xs[cut:]) if p]
    urls = [f'{BASE}.ascii?z[{ys[0]}:{stride}:{ys[-1]}]'
            f'[{p[0]%WIDTH}:{stride}:{p[-1]%WIDTH}]' for p in parts]
    data = dict(x0=(xs[0]+.5)/60-180, y0=(ys[0]+.5)/60-90, step=stride/60,
                step_minutes=stride, bbox=list(bbox), point=point, wraps=bbox[0]>bbox[2],
                width=len(xs), height=len(ys), source=urls, metadata=BASE+'.das',
                credit=CREDIT, period='ETOPO 2022 v1', limit=NOTE, units='m', vertical='EGM2008')
    return data, parts, ys


def request(url):
    with urlopen(url, timeout=90) as response:
        raw = response.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError('回應大於 4 MB，停止取用')
    return raw.decode('ascii')


def decode(text, xs, ys):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    ny, nx = len(ys), len(xs)
    if not lines or lines[0] != 'Dataset {' or not any('ETOPO_2022_v1_60s_N90W180_surface.nc;' in r for r in lines):
        raise ValueError('回應並非 ETOPO 2022 高程')
    pos = lines.index(f'z.z[{ny}][{nx}]')+1
    if len(lines) != pos+ny+4:
        raise ValueError('資料不完整')
    for name, indices, offset, index in [('lat',ys,90,pos+ny), ('lon',xs,180,pos+ny+2)]:
        coords = list(map(float, lines[index+1].split(',')))
        if lines[index] != f'z.{name}[{len(indices)}]' or len(coords) != len(indices):
            raise ValueError('格網維度不符')
        if any(not math.isclose(c, (i%WIDTH+.5)/60-offset, abs_tol=1e-7, rel_tol=0)
               for c,i in zip(coords,indices)):
            raise ValueError('經緯度位置不符')
    rows = []
    for j,line in enumerate(lines[pos:pos+ny]):
        fields = line.split(',')
        if fields[0] != f'[{j}]' or len(fields) != nx+1:
            raise ValueError('高程欄位位置不符')
        values = list(map(float,fields[1:]))
        rows.append([None if v == -99999 or math.isnan(v) else v for v in values])
    return rows


def validate(data):
    if not isinstance(data,dict) or type(data.get('point')) != bool:
        raise ValueError('格式不符，請使用 elevation.py 產生的新檔')
    expected, _, _ = plan(data.get('bbox',[]),data.get('step_minutes'),data['point'])
    if any(data.get(k) != v for k,v in expected.items()):
        raise ValueError('格網範圍、格式或來源與規劃不符')
    rows=data.get('rows')
    if not isinstance(rows,list) or len(rows)!=expected['height']:
        raise ValueError('高程列數不符')
    count=0
    for row in rows:
        if not isinstance(row,list) or len(row)!=expected['width']:
            raise ValueError('高程欄數不符')
        for val in row:
            if val is not None:
                if not number(val) or not -12000 < val < 9100:
                    raise ValueError('高程超出合理範圍')
                count+=1
    if not count:
        raise ValueError('全部格點缺值，停止計算')
    return data


def load_grid(path):
    with Path(path).open('rb') as src:
        raw=src.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError('高程檔案過大')
    return validate(json.loads(raw))


def download(bbox, step=None, point=False, fetch=request):
    data, parts, ys = plan(bbox,step,point)
    rows = [[] for _ in ys]
    for xs,url in zip(parts,data['source']):
        for target,row in zip(rows,decode(fetch(url),xs,ys)):
            target.extend(row)
    data['rows']=rows
    return validate(data)


def main():
    p=argparse.ArgumentParser(description='按需擷取 NOAA 全球高程，無須下載全球整檔。')
    region=p.add_mutually_exclusive_group(required=True)
    region.add_argument('--bbox',type=float,nargs=4,metavar=('W','S','E','N'),help='西 南 東 北；西大於東時跨換日線')
    region.add_argument('--point',type=float,nargs=2,metavar=('LON','LAT'),help='單點經度 緯度')
    p.add_argument('--step',type=int,help='抽樣間隔（角分），省略時自動控制最多 12 萬格')
    p.add_argument('--plan',action='store_true',help='僅列網址和範圍，不連線')
    p.add_argument('--out',type=Path,help='新檔路徑，不覆寫現有檔')
    args=p.parse_args()
    bbox=args.bbox or args.point*2
    try:
        if args.plan:
            print(json.dumps(plan(bbox,args.step,bool(args.point))[0],ensure_ascii=False,indent=2))
            return
        if not args.out or args.out.exists():
            p.error('請透過 --out 指定未使用的新檔名')
        data=download(bbox,args.step,bool(args.point))
        text=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        with args.out.open('x',encoding='utf8') as target:
            target.write(text+'\n')
        print(f"{data['width']} × {data['height']} 格，間距 {data['step_minutes']} 角分。{CREDIT}")
    except (OSError,ValueError,TypeError) as exc:
        p.error(str(exc))


if __name__=='__main__':
    main()
