"""Run offline. Optional argument: directory containing SHA-256 pinned MOI source files."""
import csv, hashlib, json, sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
TW = ROOT.parent/'taiwan'
def read(path):
    return json.loads(path.read_bytes())

def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)

def original(folder,key):
    path = folder/key
    assert hashlib.sha256(path.read_bytes()).hexdigest() == read(TW/'inputs.json')[key]['sha256']
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f)
        next(rows)
        for r in rows:
            if r:
                yield r

def town(code):
    return {'64000051':'64000050','64000052':'64000050','64000121':'64000120','64000122':'64000120'}.get(code,code)

def test_annual(folder=None):
    cards = read(ROOT/'index.json')
    names = {r[0]:r[1] for r in read(ROOT.parents[2]/'geo/town.json')}
    assert [c['id'] for c in cards] == [f'TWA{i}' for i in range(2018,2026)]
    metrics = ('births','deaths','natural_change','move_in','move_out','net_moves')
    checks = read(TW/'checks.json')
    assert len(checks)==12
    raw_count = 0
    for c in cards:
        year = c['period']
        rows = read(ROOT.parent/c['json'])
        lookup = {r['code']:r for r in rows}
        assert len(rows)==len(lookup)==c['count']==368
        assert {k:r['name'] for k,r in lookup.items()} == names
        assert c['id']=='TWA'+year and c['source']==c['sources'][0]
        assert len(c['inputs'])==len(set(c['inputs']))==24
        assert set(c['sources'])=={'https://data.gov.tw/dataset/'+k.split('_')[0] for k in c['inputs']}
        expected = Counter()
        for series,fields in [('MI',metrics[3:]),('VS',metrics[:3])]:
            for m in range(1,13):
                for r in table(TW/f'TW{series}{year}{m:02d}.csv'):
                    for key in fields:
                        expected[r['code'],key]+=int(r[key])
        for r,flat in zip(rows,table(ROOT.parent/c['csv']),strict=True):
            assert list(r)==c['fields'] and r['period']==year
            assert all(flat[k]==str(v) for k,v in r.items())
            assert flat['license']==c['license'] and flat['attribution']==c['credit']
            assert flat['source'].split()==c['sources']
            for k in metrics:
                assert r[k]==expected[r['code'],k]
        for claim in checks:
            if claim['year']!=year:continue
            metric = claim['field']
            assert sum(r[metric] for r in rows)==claim['total']
            if folder:
                totals = Counter()
                for r in original(folder,claim['input']):
                    assert int(r[0])+1911==int(year) and '登記' in r[1]
                    totals[town(r[2].zfill(8))]+=int(r[6])
                assert dict(totals)=={k:r[metric] for k,r in lookup.items()},claim
        if folder:
            sums = Counter()
            dates = set()
            for key in c['inputs']:
                migration = key.startswith('77144')
                date = None
                for r in original(folder,key):
                    if date is None:date=r[0]
                    assert date==r[0] and int(date[:-2])+1911==int(year)
                    code=town(r[1].zfill(11)[:8])
                    assert code in names
                    if migration:
                        sums[code,'move_in']+=sum(map(int,r[6:34]))
                        sums[code,'move_out']+=sum(map(int,r[36:64]))
                    else:
                        sums[code,'births']+=int(r[5])+int(r[6])
                        sums[code,'deaths']+=int(r[8])+int(r[9])
                    raw_count+=1
                dates.add((migration,date[-2:]))
            assert dates=={(k,f'{i:02d}') for i in range(1,13) for k in [False,True]}
            for code,r in lookup.items():
                for k in ['births','deaths','move_in','move_out']:
                    assert sums[code,k]==r[k],(year,code,k)
        print(year,*(sum(r[k] for r in rows) for k in metrics))
    print('PASS 2944 town-years, 17664 annual values')
    if folder:print('MOI raw monthly rows',raw_count,'and 4416 alternate annual values checked')

if __name__=='__main__':
    test_annual(Path(sys.argv[1]) if len(sys.argv)>1 else None)
