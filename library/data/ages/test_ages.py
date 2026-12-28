"""Offline checks; optionally recount MOI source files using header names."""
import csv, hashlib, json, re, sys
from pathlib import Path
from collections import Counter, defaultdict

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def read(path):
    return json.loads(path.read_bytes())
def records(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def test_ages(raw=None):
    index=read(HERE/'index.json')
    assert [item['id'] for item in index]==['AGE'+str(y) for y in range(2018,2026)]
    count=0
    for item in index:
        y=item['period']
        rows=read(HERE/(item['id']+'.json'))
        table=records(HERE/(item['id']+'.csv'))
        assert len(rows)==len(table)==len({r['code'] for r in rows})==368
        if y in ('2020','2025'):
            reference={r['行政區']:int(r['年底人口']) for r in records(ROOT/'samples'/('T36'+str(int(y)-1911)+'.csv'))}
        else:
            reference={r['name']:r['population'] for r in read(HERE.parent/'taiwan'/('TWPD'+y+'.json'))}
        assert {r['name']:r['population'] for r in rows}==reference,y
        for r,t in zip(rows,table):
            assert all(t[k]==str(v) for k,v in r.items())
            assert all(t[k]==item[k] for k in ('source','credit','license'))
            pop,work=r['population'],r['age15_64']
            assert r['age0_14']+r['age65']==pop-work and r['period']==y
            for a,b,k in [(r['age65'],pop,'senior_pct'),(pop-work,work,'dependency_ratio')]:
                assert (a*20000+b)//(2*b)==round(100*r[k])
        if y=='2025':
            assert {r['name']:r['age65'] for r in rows}=={r['鄉鎮市區']:int(r['高齡人口']) for r in records(ROOT/'samples/C08.csv')}
        if y<='2020':
            for county in records(ROOT/'samples/C42.csv'):
                if county['年底']!=y:continue
                for field,key in [('幼年人口','age0_14'),('高齡人口','age65')]:
                    assert sum(r[key] for r in rows if r['name'].startswith(county['縣市']))==int(county[field])
        if raw:
            source=raw/y
            assert hashlib.sha256(source.read_bytes()).hexdigest()==item['input']['sha256']
            sums=defaultdict(Counter)
            with source.open(encoding='utf-8-sig',newline='') as f:
                for village in csv.DictReader(f):
                    name=re.sub('^(高雄市(?:鳳山|三民))[一二]$',r'\1區',village['區域別'].replace('　',''))
                    count+=1
                    for col,val in village.items():
                        if '歲-' in col or '歲以上-' in col:
                            age=int(col.split('歲')[0])
                            sums[name]['age65' if age>=65 else 'age15_64' if age>=15 else 'age0_14']+=int(val)
            for r in rows:
                assert all(sums[r['name']][k]==r[k] for k in ('age0_14','age15_64','age65'))
        print('PASS',y,flush=True)
    if raw:assert count==62010
if __name__=='__main__':
    test_ages(Path(sys.argv[1]) if len(sys.argv)>1 else None)
