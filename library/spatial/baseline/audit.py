"""Independent inventory, row, eligibility, pairing and numeric audit for both periods."""
import csv, hashlib, json, struct, sys, tarfile
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(file):
    return json.loads(file.read_bytes())

def check(archive):
    meta = load(HERE/'provenance.json')
    assert meta['sha256'] == load(HERE.parent/'climate/provenance.json')['sha256']
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == meta['sha256']
    pool = {entry['id'][3:] for entry in load(HERE.parent/'climate/index.json')}
    values = {sid: [[[] for _ in range(12)] for _ in range(2)] for sid in pool}
    inventory = {}
    seen = set()
    with tarfile.open(archive, 'r|gz') as t:
        for entry in t:
            if entry.name.endswith('.inv'):
                for line in t.extractfile(entry):
                    sid, lat, lon, height, *_ = line.decode('ascii').split()
                    if sid in pool:
                        assert sid not in inventory
                        inventory[sid] = (float(lat),float(lon),float(height))
            elif entry.name.endswith('.dat'):
                assert entry.name == meta['version']
                for line in t.extractfile(entry):
                    if line[:11].decode() not in pool:
                        continue
                    sid_raw, year_raw, kind, *months = struct.unpack('11s4s4s'+'8s'*12,line.rstrip(b'\r\n'))
                    sid = sid_raw.decode()
                    year = int(year_raw)
                    if not 1961 <= year <= 2020:
                        continue
                    assert kind == b'TAVG' and (sid,year) not in seen
                    seen.add((sid,year))
                    for m, block in enumerate(months):
                        value, _, flag, _ = struct.unpack('5sccc',block)
                        if flag == b' ' and int(value) != -9999:
                            values[sid][int(year>1990)][m].append(int(value))
    assert pool == set(inventory)
    cards = load(HERE/'index.json')
    eligible = {s for s, pair in values.items() if min(map(len,pair[0])) >= 27}
    assert len(cards) == len(eligible) and {c['id'] for c in cards} == {'TB-'+s for s in eligible}
    assert {p.stem for p in HERE.glob('TB-*.csv')} == {p.stem for p in HERE.glob('TB-*.json')} == {c['id'] for c in cards}
    n = 0
    for card in cards:
        sid = card['id'][3:]
        assert card['paired_id'] == 'TN-'+sid
        lat,lon,h = inventory[sid]
        for p, (folder, key, period) in enumerate([('baseline',card['id'],'1961–1990'),('climate',card['paired_id'],'1991–2020')]):
            root = HERE.parent/folder
            data = load(root/(key+'.json'))
            if not p:
                assert all(data[k]==v for k,v in card.items())
            assert data['station']==sid and data['id']==key and data['region']==sid[:2]
            assert (data['lat'],data['lon'],data['altitude_m']) == (lat,lon,None if h==-999 else h)
            assert data['period']==period and data['version']==meta['version'] and data['unit']=='°C'
            with (root/(key+'.csv')).open(encoding='utf-8-sig',newline='') as f:
                table = list(csv.DictReader(f))
            assert len(table) == len(data['rows']) == data['count'] == 12
            for m, sample in enumerate(values[sid][p]):
                assert 27<=len(sample)<=30
                expected = round(Fraction(sum(sample),len(sample)))/100
                assert data['rows'][m]==[m+1,expected,len(sample)]
                r = table[m]
                assert (r['station'],float(r['lat']),float(r['lon']),r['period'])==(sid,lat,lon,period)
                assert (int(r['month']),float(r['mean_C']),int(r['years_used']))==(m+1,expected,len(sample))
                n += 1
    print('PASS',len(cards),'paired stations,',n,'monthly values across both periods')
if __name__ == '__main__':
    check(Path(sys.argv[1]))
