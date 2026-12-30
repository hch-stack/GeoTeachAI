"""Public Python 3.9+ workflow. Only vetted data files are fetched at runtime."""
from urllib.parse import urlencode
import argparse, csv, hashlib, io, json, tempfile
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import choose,intent
else:
    import choose,intent

def plan(refs):
    r=refs[0]
    change=len(refs)==2 and r['series']==refs[1]['series']
    total=r['kind']=='總量' and not change
    world=r['scope']=='world'
    if any(w in r['title'] for w in ('農','作物','林','土地','耕','穀','面積','收量')):
        layer,why='rivers','河川作為水系位置參照，不能據此推論灌溉或產量。'
    elif any(w in r['title'] for w in ('人口','所得','戶','都市','城鎮','刑案','生產毛額','工業','服務業')):
        layer,why=('cities' if world else 'places'),'城市或城鎮只標示位置，不代表人口實際分布或事件地點。'
    else:
        layer,why='latitude','以緯線比較區位，勿僅依緯度推論成因。'
    return dict(method='新年減舊年，僅比較共同地區' if change else
                '兩指標僅比共同地區，分圖判讀，不可由並列推論因果' if len(refs)==2 else
                '比較總量，圓面積隨數值改變' if total else '比較地區差異，依分位數分層',
                map_type='比例符號圖' if total else '分層設色圖',
                layer=layer,reason=why,change=change,
                unit='百分點' if change and r['unit']=='%' else r['unit'],
                mode='amount' if total else 'percent' if not change and r['unit']=='%' else 'intensity')

def asset(path,pins):
    if path not in pins:raise ValueError('底圖不在清單')
    with urlopen(choose.BASE+path,timeout=45) as response:
        raw=response.read(5000000)
        if response.geturl()!=choose.BASE+path or hashlib.sha256(raw).hexdigest()!=pins[path]:
            raise ValueError('底圖版本不符，請重新下載工具。')
    return json.loads(raw)

def produce(result,files,render,assets,overlay=True,offline=False):
    refs=result['evidence']
    r=refs[0]
    p=plan(refs)
    values=[]
    for ref in refs:
        raw=files[ref['key']+'.csv']
        values.append({x['地區']:Decimal(x['數值']) for x in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))})
    common=sorted(set.intersection(*(set(d) for d in values)))
    if len(common)<2:raise ValueError('共同地區不足')
    title=(r['year']+'−'+refs[1]['year']+'年 '+r['title']+'差額' if p['change'] else choose.full_name(r))
    rows=[['地區',title]]
    buf=io.StringIO(newline='')
    w=csv.writer(buf)
    w.writerow(['地區']+[choose.full_name(x)+'（'+x['unit']+'）' for x in refs]+['製圖值（'+p['unit']+'）'])
    for k in common:
        a=[d[k] for d in values]
        v=format(a[0]-a[1] if p['change'] else a[0],'f')
        rows.append([k,v])
        w.writerow([k,*a,v])
    scale=r['scope']
    params=dict(scale=scale,mode=p['mode'],unit=p['unit'],layers=result.get('selected_layers',[p['layer']]) if overlay else [])
    shapes=assets('geo/'+scale+'.json')
    layers=assets('overlay-'+('world' if scale=='world' else 'tw')+'.json') if overlay else None
    svg,note,items=json.loads(render.teacher_map(dict(params=params,credit=r['agency']),rows,shapes,layers))
    if dict(items)!={k:float(v) for k,v in rows[1:]}:raise ValueError('圖值不一致')
    report=dict(result,verified=not offline,snapshot_checked=True,note='使用站內留存資料，已核對檔案，未即時查證官方原表。' if offline else '已由官方原檔重建並核對節錄值，非獨立第二來源。',
                analysis=p,drawn_layers=params['layers'],legend=note,count=len(common),
                excluded=[sorted(set(d)-set(common)) for d in values])
    extra={}
    if len(refs)==2 and not p['change']:
        other=refs[1]
        second=[['地區',choose.full_name(other)]]+[[k,format(values[1][k],'f')] for k in common]
        cfg=dict(params,mode=plan([other])['mode'],unit=other['unit'])
        svg2,note2,items2=json.loads(render.teacher_map(dict(params=cfg,credit=other['agency']),second,shapes,layers))
        if dict(items2)!={k:float(values[1][k]) for k in common}:raise ValueError('第二張圖配對失敗')
        extra={'second.svg':svg2.encode(),'second-print.svg':render.print_svg(svg2).encode()}
        if all(x['kind']!='總量' for x in refs):
            report['association']=dict(spearman=intent.rank_association([(k,values[0][k],values[1][k]) for k in common]),
                n=len(common),note='各地區等權，並列值取平均名次。僅描述共同地區的排序關係，不代表因果或個人關係。數值無變異或不足三區不計算。')
        report['second']=dict(legend=note2,map_type=plan([other])['map_type'],unit=other['unit'])
    numbers={k:Decimal(v) for k,v in rows[1:]}
    report['extremes']={name:dict(value=str(val),places=[k for k in common if numbers[k]==val])
                        for name,val in [('max',max(numbers.values())),('min',min(numbers.values()))]}
    report['coverage']='僅計入有值的共同地區。差額取新年減舊年，不是年成長率。' if p['change'] else '僅計入有資料的地區。'
    return {**extra,'map.svg':svg.encode(),'print.svg':render.print_svg(svg).encode(),
            'values.csv':buf.getvalue().encode('utf-8-sig'),
            'report.json':json.dumps(report,ensure_ascii=False,indent=2).encode(),**files}

def main(offline=False):
    import rendering
    from pins import ASSETS, RECORDS
    parser=argparse.ArgumentParser()
    parser.add_argument('label',nargs='?')
    parser.add_argument('--list',action='store_true')
    parser.add_argument('--compare',default='')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--no-overlay',action='store_true')
    args=parser.parse_args()
    read=choose.reader
    if offline:
        import sys,zipfile
        bundle=zipfile.ZipFile(sys.argv[0])
        def read(path):
            if path.startswith('studio/'):return {}
            return json.loads(bundle.read(path))
    if args.list or not args.label:
        print(json.dumps(read('official/finder.json')['series'],ensure_ascii=False))
        return 0
    finder=read('official/finder.json')
    exact={choose.normalize(y+'年'+r['label']) for r in finder['series'] for y in r['years']}
    query=args.label
    picked=None
    if not args.compare and choose.normalize(query) not in exact:
        picked=intent.resolve(query,finder)
        if picked['action']=='browser':
            print(json.dumps(picked,ensure_ascii=False))
            return 0 if args.plan else 2
        if picked['action']!='resolved':
            print(json.dumps(picked,ensure_ascii=False))
            return 2
        query,*rest=picked['labels']
        args.compare=rest[0] if rest else ''
    def lookup(path):
        return finder if path=='official/finder.json' else read(path)
    result=choose.choose(query,args.compare,read=lookup)
    if result['action']!='snapshot':
        print(json.dumps(result,ensure_ascii=False))
        return 2
    for r in result['evidence']:
        if record_hash(r)!=RECORDS.get(r['key']):raise ValueError('資料目錄有變更，請更新工具。')
    recommendation=plan(result['evidence'])
    selected=[] if args.no_overlay else picked['layers'] if picked else [recommendation['layer']]
    result['selected_layers']=selected
    result['browser']=result['map'] if not selected else result['map'].removesuffix('#map')+'&'+urlencode({'圖層':','.join(selected)})+'#map'
    print(json.dumps(dict(recommendation=recommendation,layers=selected,map=result['browser'],verified=False),ensure_ascii=False),flush=True)
    if args.plan:return 0
    if offline:
        files={}
        for ref in result['evidence']:
            key=ref['key']+'.csv'
            raw=bundle.read('official/'+key)
            if hashlib.sha256(raw).hexdigest()!=ref['csv_sha256']:raise ValueError('留存資料有異動')
            files[key]=raw
        def assets(path):
            raw=bundle.read(path)
            if hashlib.sha256(raw).hexdigest()!=ASSETS[path]:raise ValueError('底圖不符')
            return json.loads(raw)
    else:
        files=choose.verify(result)
        def assets(path):return asset(path,ASSETS)
    outputs=produce(result,files,rendering,assets,not args.no_overlay,offline=offline)
    dest=Path(tempfile.mkdtemp(prefix='geoteach-',dir='.'))
    for name,data in outputs.items():(dest/name).write_bytes(data)
    print(json.dumps(dict(folder=str(dest),verified=not offline,snapshot_checked=True,files=list(outputs)),ensure_ascii=False))
    return 0

def record_hash(r):
    return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
