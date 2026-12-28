"""Derive the 1961–1990 climatology for eligible stations in the 1991–2020 catalog."""
import csv, hashlib, json, sys, tarfile
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODERN = ROOT.parent / 'climate'
PERIOD = '1961–1990'
FIELDS = ['month', 'mean_C', 'years_used']
REFERENCE = 'Menne et al. (2018) https://doi.org/10.1175/JCLI-D-18-0094.1'

def read(path):
    return json.loads(path.read_bytes())

def write(name, obj):
    (ROOT/name).write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

def build(archive):
    metadata = read(MODERN/'provenance.json')
    if hashlib.sha256(archive.read_bytes()).hexdigest() != metadata['sha256']:
        raise ValueError('Archive differs from the paired 1991–2020 release')
    catalog = read(MODERN/'index.json')
    obs = {c['id'][3:]: {} for c in catalog}
    assert len(obs) == len(catalog)
    with tarfile.open(archive, 'r|gz') as tar:
        for member in tar:
            if member.name != metadata['version']:
                continue
            for line in tar.extractfile(member):
                station = line[:11].decode()
                if station not in obs:
                    continue
                year = int(line[11:15])
                if not 1961 <= year <= 1990:
                    continue
                assert line[15:19] == b'TAVG' and year not in obs[station]
                obs[station][year] = [
                    int(line[j:j+5]) if line[j+6:j+7] == b' ' and line[j:j+5] != b'-9999' else None
                    for j in range(19, 115, 8)]
    index = []
    for c in catalog:
        station = c['id'][3:]
        months = [[r[m] for r in obs[station].values() if r[m] is not None] for m in range(12)]
        if min(map(len, months)) < 27:
            continue
        paired = read(ROOT.parent/c['json'])
        assert paired['station'] == station and paired['version'] == metadata['version']
        key = 'TB-' + station
        obj = dict(id=key, title=c['title']+'（'+PERIOD+'）', region=c['region'], period=PERIOD,
                   unit='°C', count=12, source=c['source'], license='NOAA NCEI GHCNm v4 QCF · Menne et al. (2018) · GeoTeachAI 衍生統計，引用請署名',
                   limit='每月至少 27 個有效年。均一化單站月均溫，非官方常年值或區域平均。可與同站 1991–2020 同月比較，兩期差異不能直接推論成因或逐年趨勢。',
                   csv='baseline/'+key+'.csv', json='baseline/'+key+'.json', lat=c['lat'], lon=c['lon'], paired_id=c['id'])
        rows = [[m, float((Decimal(sum(v))/(100*len(v))).quantize(Decimal('.01'), rounding=ROUND_HALF_EVEN)), len(v)]
                for m, v in enumerate(months, 1)]
        assert all(-90 < r[1] < 60 and 27 <= r[2] <= 30 for r in rows)
        with (ROOT/(key+'.csv')).open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['station','lat','lon','period',*FIELDS])
            writer.writerows([[station,c['lat'],c['lon'],PERIOD,*r] for r in rows])
        write(key+'.json', dict(**obj, station=station, altitude_m=paired['altitude_m'], fields=FIELDS,
                               rows=rows, credit=REFERENCE, version=metadata['version']))
        index.append(obj)
    assert index
    metadata['method'] = '1961–1990. Paired by GHCNm identifier with the climate catalog. Exclude missing values and nonblank QC flags. Require 27+ valid years for every month. Half-even rounding to 0.01 °C. No raw data redistributed.'
    metadata['credit'] = REFERENCE
    write('provenance.json', metadata)
    write('index.json', index)
    print(len(index), 'paired stations in', len({c['region'] for c in index}), 'FIPS groups')

if __name__ == '__main__':
    build(Path(sys.argv[1]))
