"""Match six town indicators to the December MOI village age series."""
import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from official.local_tw import population, TOWN_CODES
from monitor_taiwan import download
from check_power import digest, checked, sha256

FIELDS={'population':'pop','age0_14':'child','age15_64':'working','age65':'senior',
        'senior_pct':'seniorpct','dependency_ratio':'dependency'}
YEARS=range(2018,2026)


def compare(year,towns):
    key=f'AGE{year}'
    hashes=[]
    for suffix in ['csv','json']:
        p=Path(f'library/data/ages/{key}.{suffix}')
        hashes.append(digest(p))
        with p.open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f)) if suffix=='csv' else json.load(f)
        checked(len(rows)==368 and {r['name'] for r in rows}==towns.keys(),'鄉鎮有缺漏或重複')
        for r in rows:
            name=r['name']
            checked(str(r['period'])==str(year) and r['code']==TOWN_CODES[name],name+' 年份或代碼不同')
            for local,official in FIELDS.items():
                checked(Decimal(str(r[local]))==Decimal(towns[name][official]),name+' '+local+' 不符')
    return hashes


def audit():
    sources=json.loads(Path('official/sources.json').read_bytes())
    result=dict(date=datetime.now(timezone.utc).date().isoformat(),records={},pending={})
    for year in YEARS:
        key=f'AGE{year}'
        try:
            src=sources['twlocalhomes'+str(year)]
            raw=download(src['download'])
            checked(sha256(raw).hexdigest()==src['raw_sha256'],'原表版本變動，須複核')
            hashes=compare(year,population(raw,year))
            result['records'][key]=dict(source=src['source'],url=src['download'],sha256=src['raw_sha256'],
                                        hashes=hashes,checks=368*len(FIELDS))
        except Exception as e:
            result['pending'][key]=str(e)[:160]
    return result


def reviewed(report):
    sources=json.loads(Path('official/sources.json').read_bytes())
    for year in YEARS:
        key='AGE'+str(year)
        p=report['records'].get(key)
        src=sources['twlocalhomes'+str(year)]
        if not p or key in report['pending'] or p['checks']!=368*len(FIELDS):
            continue
        if (p['source']==src['source']=='https://data.gov.tw/dataset/77132' and p['url']==src['download']
            and p['sha256']==src['raw_sha256'] and
            p['hashes']==[digest(f'library/data/ages/{key}.{s}') for s in ['csv','json']]):
            yield key


if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
