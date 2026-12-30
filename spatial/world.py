"""Fetch a local working set at one WGS84 point. No alteration of the snapshot."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from urllib.request import urlopen
if __package__:
    from . import analyze, surface
else:
    import analyze, surface


def geology(x, y):
    x, y = surface._coords(x, y)
    url = f'https://macrostrat.org/api/v2/geologic_units/map?lat={y}&lng={x}'
    with urlopen(url, timeout=25) as response:
        doc = json.loads(response.read(2000000))['success']
    return geology_result(x,y,url,doc)

def geology_result(x,y,url,doc):
    if doc.get('v') != 2 or doc.get('license') != 'CC-BY 4.0':
        raise ValueError('請複核 Macrostrat 格式或授權。')
    features = []
    for r in doc['data']:
        young, old = r.get('t_age'), r.get('b_age')
        for age in [young, old]:
            if age is not None and not (type(age) in (int,float) and 0 <= age <= 4600):
                raise ValueError('無效的地質年齡')
        p = dict(name=f'{x}°, {y}°', map_id=str(r['map_id']), source_id=str(r['source_id']),
                 unit=r.get('name') or None, lithology=r.get('lith') or None,
                 scale=r.get('scale'), young_ma=young, old_ma=old,
                 source_interval=r.get('best_int_name'),
                 age_note='依原圖單元判讀。不同年代表的紀界可能略有差距，不由微小重疊判定跨紀。',
                 reference=doc.get('refs',{}).get(str(r['source_id'])), source=url,
                 overlapping_periods=analyze.period_candidates(young,old))
        features.append(dict(type='Feature', geometry=dict(type='Point', coordinates=[x,y]), properties=p))
    if not features:
        raise ValueError('查無地質圖件，不能推定岩性或年代。')
    return dict(type='FeatureCollection',features=features)


def fetch(x,y,keys,out):
    x,y = surface._coords(x,y)
    out.mkdir(parents=True,exist_ok=False)
    index = {}
    report = dict(lon=x,lat=y,errors={},results={},limits='各層尺度不同，僅同位置對照，不推因果。')
    for k in dict.fromkeys(keys):
        try:
            spec = dict(analyze.INDEX[k])
            if k=='geology':
                data = geology(x,y)
                report['results'][k]=[f['properties'] for f in data['features']]
                source=data['features'][0]['properties']['source']
            elif k=='soil':
                f=surface.soil(x,y)
                data=dict(type='FeatureCollection',features=[f])
                report['results'][k]=f['properties']
                source=f['properties']['source']
            else:
                tile=surface.cover(x,y)
                data=[tile]
                source=tile['source']
                code=analyze.sample(tile,x,y)
                report['results'][k]=dict(code=code,label=spec['classes'].get(str(code),'缺值'),source=source)
                delta=tile['step']/2
                w,s=tile['x0']-delta,tile['y0']-delta
                report['bbox']=[w,s,w+120*tile['step'],s+120*tile['step']]
                report['card']=tile['card']
            raw=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
            (out/spec['file']).write_bytes(raw)
            spec['limit']={'soil':'模型估計，不代表實測或全區。','cover':'單一局部視窗，不能推論整區或土地用途。','geology':'同點可能有多種比例尺。以原圖為準，不由年代重疊推定跨紀。'}[k]
            if k=='geology':
                spec['source']=[source]+spec['source'][12:]
            spec.update(count=len(data if k=='cover' else data['features']),source=spec['source'] if k=='geology' else [source],
                        sha256=hashlib.sha256(raw).hexdigest(),title={'geology':'地質圖件位置','soil':'土壤模型查詢點','cover':'土地覆蓋視窗'}[k])
            index[k]=spec
        except (KeyError,TypeError,ValueError,RuntimeError,OSError) as err:
            report['errors'][k]=str(err)
            report['results'].pop(k,None)
    for name in ['layers.json','result.json']:
        (out/name).write_text(json.dumps(index if name=='layers.json' else report,ensure_ascii=False,indent=2),encoding='utf8')
    for name in ['analyze.py','map_layers.py']:
        shutil.copyfile(analyze.ROOT/name,out/name)
    if 'cover' in index:
        import subprocess,sys
        printer=analyze.ROOT/'print_svg.py'
        if not printer.exists():printer=analyze.ROOT.parent/'print_svg.py'
        shutil.copyfile(printer,out/'print_svg.py')
        subprocess.run([sys.executable,'map_layers.py','cover',*(['soil'] if 'soil' in index else ['geology'] if 'geology' in index else []),
                        '--card',report['card'],'--bbox',*map(str,report['bbox']),'--title',f'2021 土地覆蓋 · {x}°, {y}°',
                        '--output','map.svg'],cwd=out,check=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lon',type=float)
    p.add_argument('lat',type=float)
    p.add_argument('--layers',choices=['soil','cover','geology'],nargs='+',default=['soil','cover','geology'])
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    res=fetch(a.lon,a.lat,a.layers,a.out)
    print(json.dumps(res,ensure_ascii=False,indent=2))
    if res['errors']:raise SystemExit(2)
