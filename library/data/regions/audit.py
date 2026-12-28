"""Compare series-major original WDI cells with year-major JSON and CSV independently."""
import csv, hashlib, io, json, sys, zipfile
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parent
def read(path):
    return json.loads((root/path).read_text(encoding='utf-8'), parse_float=Decimal)

def audit(path):
    meta = read('sources.json')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == meta['sha256'] == read('../world/provenance.json')['sha256']
    original = {}
    with zipfile.ZipFile(path) as archive:
        with archive.open('WDICSV.csv') as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig'))
            header = next(reader)
            columns = {y:header.index(str(y)) for y in range(1990,2025)}
            for row in reader:
                if row[1] in {'AFE','AFW','SSF','MEA','EAS','NAC','SAS','LCN','ECS','WLD'} and row[3] in meta['indicators']:
                    assert row[3] in read_fields and meta['indicators'][row[3]]['License Type']=='CC BY-4.0'
                    for y,i in columns.items():
                        key = row[1],y,row[3]
                        assert key not in original
                        original[key] = Decimal(row[i]) if row[i].strip() else None
    assert len(original)==3500
    missing = 0
    for c in read('index.json'):
        d = read(c['id']+'.json')
        assert all(d[k]==v for k,v in c.items()) and c['count']==35
        assert d['fields'][1:]==read_fields and d['version']==meta['archive_date']
        with (root/(c['id']+'.csv')).open(encoding='utf-8-sig', newline='') as f:
            head, *rows = csv.reader(f)
        assert head[2:13]==d['labels'] and len(rows)==len(d['rows'])==35
        for y,raw,vals in zip(range(1990,2025),rows,d['rows']):
            assert raw[:3]==[c['name'],c['code'],str(y)] and vals[0]==y
            assert raw[13:]==[d['version'],c['source'],c['license'],c['limit']]
            for j,indicator in enumerate(read_fields,1):
                v = original.pop((c['code'],y,indicator))
                assert v==vals[j] and v==(Decimal(raw[j+2]) if raw[j+2] else None), (c['code'],y,indicator,v,vals[j])
                if v is None:
                    missing += 1
                elif indicator.endswith('.ZS'):
                    assert 0<=v<=100
                elif indicator=='SP.POP.TOTL':
                    assert v>0 and v==int(v)
            assert vals[3]+vals[4]<=100
    assert not original
    print('PASS',3500-missing,'values and',missing,'missing')

if __name__ == '__main__':
    read_fields = read('../profiles/REGUSA.json')['fields'][1:]
    audit(Path(sys.argv[1]))
