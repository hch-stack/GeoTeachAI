"""Rebuild the Taiwan release from pinned public MOI downloads. Python 3.10+, stdlib."""
import csv, json, re, hashlib, tempfile, urllib.request, sys
from pathlib import Path
from collections import defaultdict, Counter
from decimal import Decimal

ROOT=Path(__file__).resolve().parent
INPUTS=json.loads((ROOT/'inputs.json').read_text())
CACHE=Path(sys.argv[1]) if __name__=='__main__' and len(sys.argv)>1 else Path(tempfile.gettempdir())/'geoteach-tw'
TERMS='政府資料開放授權條款第1版 https://data.gov.tw/license'
ATTR='內政部戶政司，GeoTeachAI 按鄉鎮市區重新彙整，現名與代碼配對至 2025 年界線。'
catalog=[]

def load(key):
    source=INPUTS[key]
    CACHE.mkdir(exist_ok=True,parents=True)
    f=CACHE/key
    if not f.exists():
        with urllib.request.urlopen(source['url'],timeout=60) as response:
            raw=response.read()
        assert hashlib.sha256(raw).hexdigest()==source['sha256'],('來源已更新，請先人工複核',key)
        f.write_bytes(raw)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==source['sha256'],key
    return f

def rows(key):
    with load(key).open(encoding='utf-8-sig',newline='') as f:
        for r in csv.reader(f):
            if r:yield r

def write(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')

def emit(uid,keys,title,period,unit,limit,values):
    assert set(values)==set(codes) and len(values)==368
    table=[dict(name=n,code=codes[n],period=period,**values[n]) for n in sorted(values,key=codes.get)]
    cols=list(table[0])
    for r in table:assert list(r)==cols
    write(uid+'.json',table)
    ids=list(dict.fromkeys(INPUTS[k]['dataset'] for k in keys))
    source=['https://data.gov.tw/dataset/'+n for n in ids]
    with (ROOT/(uid+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols+['attribution','source','license']);w.writeheader()
        for row in table:w.writerow(dict(**row,attribution=ATTR,source=' '.join(source),license=TERMS))
    catalog.append(dict(id=uid,title=title,region='臺灣',period=period,unit=unit,source=source[0],sources=source,
                        license=TERMS,credit=ATTR,limit=limit,csv='taiwan/'+uid+'.csv',json='taiwan/'+uid+'.json',
                        count=len(table),inputs=keys,fields=cols))

def clean(n):
    return ''.join(n.split())

def modern(n):
    if n.startswith('桃園縣'):return '桃園市'+n[3:-1]+'區'
    if n in ('苗栗縣頭份鎮','彰化縣員林鎮'):return n[:-1]+'市'
    return n

def town(n):
    return re.sub('(高雄市(?:三民|鳳山))[一二]$',r'\1區',clean(n))

def density(key):
    result={}
    for row in rows(key):
        if not row[0].strip().isdigit():continue
        if row[1].strip() in ('東沙群島','南沙群島'):
            assert not row[2].strip().isdigit();continue
        assert row[0]==key.split('_')[1],row
        n=clean(row[1]);name=modern(n)
        assert name in codes and name not in result,(key,row)
        pop=int(row[2]);a=Decimal(row[3]);d=Decimal(row[4])
        assert pop>0 and a>0 and abs(pop/a-d)<=Decimal('0.5')
        result[name]=dict(original_name=n,population=pop,area_km2=float(a),density=float(d))
    assert len(result)==368
    return result

def monthly(key):
    data=rows(key);h=next(data)
    mig=key.startswith('77144_')
    if mig:
        assert len(h)==72 and h[4:6]==['遷入人數_合計_男','遷入人數_合計_女'] and h[34:36]==['遷出人數_合計_男','遷出人數_合計_女'],key
    else:
        assert (h[4],h[7]) in [('出生數','死亡數'),('birth_total','death_total')]
    records=defaultdict(lambda:[0,0]);seen=set();stamp=None
    for r in data:
        assert len(r)==len(h) and r[0].isdigit()
        if stamp is None:stamp=r[0]
        assert stamp==r[0]
        code=r[1].zfill(11);name=town(r[2])
        assert len(code)==11 and code not in seen and code.isdigit()
        seen.add(code)
        expected=code[:8]
        if expected in ['64000051','64000052','64000121','64000122']:expected=expected[:-1]+'0'
        assert codes[name]==expected,(key,name,code)
        if mig:
            a=list(map(int,r[4:64]));assert min(a)>=0
            for j in [0,1,30,31]:assert a[j]==sum(a[j+2:j+30:2]),(key,r[1],j)
            x,y=a[0]+a[1],a[30]+a[31]
        else:
            x,b,g,y,u,v=map(int,r[4:10])
            assert x==b+g and y==u+v and min(b,g,u,v)>=0
        records[name][0]+=x;records[name][1]+=y
    assert len(records)==368 and len(seen)>7000
    period=str(int(stamp[:3])+1911)+'-'+stamp[-2:]
    if mig:assert stamp==key.split('_')[1]
    return period,records

def build():
    global codes
    codes={r[1]:r[0] for r in json.loads(load('boundaries').read_text())}
    assert len(codes)==len(set(codes.values()))==368
    catalog.clear()
    annual={};months={};crosschecks=[]
    for key,meta in INPUTS.items():
        src=meta['dataset']
        if src=='8410':
            y=str(1911+int(key.split('_')[1]))
            data=density(key)
            if y in annual:
                assert data==annual[y][1],y
                continue
            annual[y]=key,data
            if y in ('2015','2020','2025'):continue
            emit('TWPD'+y,[key],y+' 年底臺灣各鄉鎮市區人口、面積與人口密度',y,'人、平方公里、人／平方公里',
                 '密度採原表取整值。原名見 original_name。桃園、員林、頭份以現名對照，界線、面積變動須另查。東沙與南沙缺人口值，不列入。',data)
        elif src in ('77140','131138','77144'):
            period,d=monthly(key)
            mode='MI' if src=='77144' else 'VS'
            assert (period,mode) not in months
            months[period,mode]=key,d
            if mode=='MI':
                v={n:dict(move_in=x,move_out=y,net_moves=x-y) for n,(x,y) in d.items()}
                label='戶籍遷入、遷出與淨遷移'
                note='遷入含初設戶籍，淨遷移為遷入減遷出。不含另列住址變更及行政區域調整。不能當作實際移居人數或人口總變動。'
            else:
                v={n:dict(births=x,deaths=y,natural_change=x-y) for n,(x,y) in d.items()}
                label='出生、死亡與自然增減'
                note='登記月可能不同於實際事件月。自然增減為出生減死亡，未計遷徙。不能直接解讀為出生率、死亡率或總人口變化。'
            emit('TW'+mode+period.replace('-',''),[key],period+' 臺灣鄉鎮市區'+label,period,'人（登記數）',note,v)
    expected={(f'{y}-{m:02d}',k) for y in range(2018,2026) for m in range(1,13) for k in ['MI','VS']}
    assert set(months)==expected,expected-set(months)
    assert len(annual)==13
    for key,meta in INPUTS.items():
        if meta['dataset'] not in ('127529','152789'):continue
        col=int(meta['dataset']=='127529');target=Counter()
        data=rows(key);next(data);year=None
        for r in data:
            if year is None:year=str(int(r[0])+1911)
            assert year==str(int(r[0])+1911) and '登記' in r[1]
            target[town(r[3])]+=int(r[6])
        actual={n:sum(months[f'{year}-{m:02d}','VS'][1][n][col] for m in range(1,13)) for n in codes}
        assert actual==dict(target),(key,year,[(n,actual[n],target[n]) for n in actual if actual[n]!=target[n]][:4])
        crosschecks.append(dict(year=year,field=['births','deaths'][col],input=key,matched=len(actual),total=sum(actual.values())))
    write('checks.json',crosschecks)
    write('index.json',sorted(catalog,key=lambda a:a['id']))
    print(len(catalog),len(crosschecks))

if __name__=='__main__':build()
