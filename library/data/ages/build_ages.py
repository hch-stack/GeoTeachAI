"""Create town age tables using pinned December MOI single-year counts."""
import csv, hashlib, json, re, sys, tempfile, urllib.request
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
SOURCE='https://data.gov.tw/dataset/77132'
LICENSE='政府資料開放授權條款第1版 https://data.gov.tw/license'
CREDIT='內政部戶政司。GeoTeachAI 彙整村里單一年齡人口及計算比率。'
LIMIT=('12 月底戶籍人口，非實住人口。高齡占比為 65 歲以上除以總人口，扶養比為每百名 15–64 歲人口對應的幼年與高齡人口數，不代表實際扶養負擔。比率取兩位小數，跨年注意界線變動。')
def read(path):
    return json.loads(path.read_bytes())
def write(path,obj):
    (HERE/path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def ratio(a,b):
    return float((Decimal(a*100)/b).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
def build(cache):
    cache.mkdir(exist_ok=True,parents=True)
    towns={i:name for i,name,*_ in read(BASE/'geo/town.json')}
    assert len(towns)==368
    cards=[]
    for y,info in read(HERE/'inputs.json').items():
        p=cache/y
        if not p.exists():
            with urllib.request.urlopen(info['url'],timeout=90) as res:
                raw=res.read()
            assert hashlib.sha256(raw).hexdigest()==info['sha256'],y
            p.write_bytes(raw)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==info['sha256'],y
        counts={k:[0]*3 for k in towns}
        ids=set()
        with p.open(encoding='utf-8-sig',newline='') as f:
            data=csv.reader(f)
            header=next(data)
            assert header[8:]==[str(a)+('歲' if a<100 else '歲以上')+'-'+s for a in range(101) for s in ('男','女')]
            for r in data:
                if not r:continue
                assert len(r)==210 and r[0]==str(int(y)-1911)+'12'
                v=r[1]
                assert v not in ids and len(v)==11 and v.isdecimal()
                ids.add(v)
                code=v[:8]
                name=''.join(r[2].split())
                if y in ('2018','2019') and re.fullmatch('高雄市(三民|鳳山)[一二]',name):
                    code=code[:7]+'0'
                    name=name[:-1]+'區'
                assert towns[code]==name,(v,name)
                a=list(map(int,r[8:]))
                assert min(a)>=0 and sum(a)==int(r[5]) and sum(a[::2])==int(r[6]) and sum(a[1::2])==int(r[7])
                for i,group in enumerate([a[:30],a[30:130],a[130:]]):
                    counts[code][i]+=sum(group)
        rows=[]
        for code,(young,working,senior) in sorted(counts.items()):
            total=young+working+senior
            assert working>0
            rows.append(dict(name=towns[code],code=code,period=y,population=total,age0_14=young,age15_64=working,age65=senior,
                             senior_pct=ratio(senior,total),dependency_ratio=ratio(young+senior,working)))
        key='AGE'+y
        write(key+'.json',rows)
        with (HERE/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow([*rows[0],'source','credit','license'])
            for r in rows:w.writerow([*r.values(),SOURCE,CREDIT,LICENSE])
        cards.append(dict(id=key,title=y+' 年底臺灣鄉鎮市區年齡結構、高齡人口占比與扶養比',region='臺灣',period=y,
                          unit='人口（人）、高齡占比（%）、扶養比（每百名工作年齡人口）',source=SOURCE,
                          license=LICENSE,credit=CREDIT,limit=LIMIT,csv='ages/'+key+'.csv',json='ages/'+key+'.json',
                          count=len(rows),fields=list(rows[0]),villages=len(ids),input=info))
        print(y,len(ids),sum(r['population'] for r in rows))
    write('index.json',cards)
if __name__=='__main__':
    build(Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.gettempdir())/'gt-ages')
