"""Run from any directory with python3 profiles/audit_world.py WDI_CSV.zip."""
import json,csv,io,zipfile,sys,math,hashlib
from pathlib import Path
from collections import Counter

base=Path(__file__).resolve().parent
world=base.parent/'world'
def load(p):return json.loads(p.read_text(encoding='utf8'))
def read(z,key):
    with z.open(key+'.csv') as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig'))
def audit(path):
    assert load(world/'provenance.json')['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    indices=load(world/'index.json')
    assert len(indices)==len({c['id'] for c in indices})
    prof={}
    for c in load(base/'index.json'):
        packet=load(base.parent/c['json'])
        prof[c['code']]={(str(row[0]),key):n for row in packet['rows']
                          for key,n in zip(packet['fields'][1:],row[1:])}
    z=zipfile.ZipFile(path)
    economies={c['Country Code'] for c in read(z,'WDICountry') if c['Region'].strip()}
    assert economies==set(prof)==set(load(world/'economies.json'))
    md={m['Series Code']:m for m in read(z,'WDISeries')}
    expected={}
    n=Counter()
    for c in indices:
        key=c['code']
        d=load(base.parent/c['json'])
        meta=md[key]
        assert meta['License Type']=='CC BY-4.0' and meta['Periodicity']=='Annual'
        assert d['credit'].strip() and d['credit']==meta['Source']
        assert all(v==d[k] for k,v in c.items())
        assert key not in expected and not key.startswith('SP.DYN.LE00')
        with (base.parent/c['csv']).open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.reader(stream))
        assert rows[0]==d['fields'] and len(rows)==c['count']+1
        assert rows[1:]==[['' if x is None else str(x) for x in r] for r in d['rows']]
        years=rows[0][1:]
        assert years==sorted(set(years)) and len(years)>=2
        assert all(sum(r[i]!='' for r in rows[1:])>=30 for i in range(1,len(rows[0])))
        values={r[0]:r[1:] for r in rows[1:]}
        assert len(values)==len(rows)-1 and set(values)<=economies
        expected[key]=(years,values)
        if not d['definition'].strip():n['missing_definition']+=1
    for r in read(z,'WDICSV'):
        key,cid=r['Indicator Code'],r['Country Code']
        if cid not in economies or key not in expected:continue
        years,values=expected[key]
        source_row=[r[y].strip() for y in years]
        if not any(source_row):
            assert cid not in values
            continue
        assert values.pop(cid)==source_row
        n['rows']+=1
        for y,x in zip(years,source_row):
            if x:n['observations']+=1
            else:n['blank']+=1
            if (y,key) not in prof[cid]:continue
            p=prof[cid][y,key]
            if x=='' and p is None:n['same_missing']+=1
            elif x!='' and p is not None and math.isclose(float(x),p,rel_tol=1e-11,abs_tol=1e-12):n['overlap']+=1
            else:
                if n['mismatch']<6:print('difference',cid,y,key,p,x)
                n['mismatch']+=1
    assert all(not values for _,values in expected.values())
    print(len(indices),'WDI tables',dict(n))
    assert not n['mismatch']
if __name__=='__main__':audit(Path(sys.argv[1]))
