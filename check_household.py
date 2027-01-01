"""Recalculate registration-year births and deaths from pinned MOI village reports.

Run python check_household.py --year 2024 [directory_with_files_named_11301_etc].
stdout is one review record. Never publish the raw downloads or auto-approve drift.
"""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from urllib.request import urlopen

YEARS = range(2018, 2026)
FIELDS = ('births', 'deaths')
HEADERS = {
    '77140': 'statistic_yyymm,district_code,site_id,village,birth_total,birth_total_m,birth_total_f,death_total,death_m,death_f',
    '131138': '統計年月,區域別代碼,區域別,村里名稱,出生數,出生數-男,出生數-女,死亡數,死亡數-男,死亡數-女',
}
PREFIX = 'https://data.gov.tw/dataset/'
ROOT = Path('library/data')
TOWNS = 368
CHECKS = TOWNS * len(FIELDS)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def manifest(year):
    """Match by the resource actually used. The portal can list multiple files per month."""
    require(year in YEARS, '未收錄年份')
    urls = json.loads(Path(f'guide/months-{year}.json').read_bytes())
    inputs = json.loads((ROOT/'taiwan/inputs.json').read_bytes())
    cards = {r['id']: r for r in json.loads((ROOT/'taiwan/index.json').read_bytes())}
    sources = {}
    for i in range(1, 13):
        month = f'{year-1911}{i:02}'
        card = cards[f'TWVS{year}{i:02}']
        key, = card['inputs']
        resource = inputs[key]
        dataset = '77140' if int(month) < 10909 else '131138'
        require(card['period'] == f'{year}-{i:02}' and resource['dataset'] == dataset
                and card['sources'] == [PREFIX+dataset] and urls.get(month) == resource['url']
                and resource['url'].startswith('https://opdadm.moi.gov.tw/'), month+' 原表登錄不符')
        sources[month] = resource
    require(urls.keys() == sources.keys() and len(set(urls.values())) == 12, '月份缺漏或網址重複')
    return sources


def aggregate(raw, dataset, month, codes):
    reader = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    header = next(reader, [])
    require(header[:10] == HEADERS[dataset].split(','), month+' 原表欄位改變')
    seen = set()
    totals = {k:Counter() for k in FIELDS}
    for row in reader:
        require(len(row) == len(header) and row[0] == month and re.fullmatch('[0-9]{10,11}',row[1]),
                month+' 月份、村里代碼或欄數不符')
        village = row[1].zfill(11)
        require(village not in seen, month+' 重複村里 '+village)
        seen.add(village)
        # Older reports separate Kaohsiung household offices in two districts.
        name = re.sub(r'^(高雄市(?:三民|鳳山))[一二]$', r'\1區', ''.join(row[2].split()))
        code = village[:8]
        if code in ('64000051','64000052','64000121','64000122'):
            code = code[:-1]+'0'
        require(codes.get(name) == code, month+' 鄉鎮代碼與名稱不符 '+name)
        for field, start in zip(FIELDS, (4,7)):
            total, male, female = map(int, row[start:start+3])
            require(min(male,female) >= 0 and total == male + female, month+' 男女小計不符 '+village)
            totals[field][code] += total
    require(len(seen)>7000 and all(len(d)==TOWNS for d in totals.values()), month+' 覆蓋不足')
    return totals, len(seen)


def paths(key):
    folder = 'taiwan' if key.startswith('TWVS') else 'annual'
    return {ext:ROOT/f'{folder}/{key}.{ext}' for ext in ('csv','json')}


def compare(key, period, totals, codes):
    files = {ext:p.read_bytes() for ext,p in paths(key).items()}
    for rows in (json.loads(files['json']), list(csv.DictReader(io.StringIO(files['csv'].decode('utf-8-sig'))))):
        require(len(rows)==TOWNS and {r['name']:r['code'] for r in rows} == codes
                and all(r['period']==period for r in rows), key+' 期間或行政區不符')
        for field, counts in totals.items():
            require(dict(counts)=={r['code']:int(r[field]) for r in rows}, key+' '+field+' 數值不符')
    return {k:sha256(data).hexdigest() for k,data in files.items()}


def audit(folder=None, year=2025):
    months = manifest(year)
    codes = {name:code for code,name,*_ in json.loads(Path('geo/town.json').read_bytes())}
    require(len(codes)==len(set(codes.values()))==TOWNS, '界線代碼不完整')
    inputs = {}
    annual = {k:Counter() for k in FIELDS}
    for month, source in months.items():
        if folder:
            raw = (Path(folder)/month).read_bytes()
        else:
            with urlopen(source['url'],timeout=60) as f:
                raw = f.read()
        digest = sha256(raw).hexdigest()
        require(digest == source['sha256'], month+' 原始檔已變動，需人工複核')
        totals, rows = aggregate(raw, source['dataset'], month, codes)
        key = f'TWVS{year}{month[-2:]}'
        hashes = compare(key, f'{year}-{month[-2:]}', totals, codes)
        inputs[month] = dict(url=source['url'],sha256=digest,source=PREFIX+source['dataset'],
                             rows=rows,card=key,checks=CHECKS,hashes=hashes)
        for field in FIELDS:
            annual[field].update(totals[field])
    hashes = compare('TWA'+str(year), str(year), annual, codes)
    origins = list(dict.fromkeys(item['source'] for item in inputs.values()))
    return dict(date=datetime.now(timezone.utc).date().isoformat(),
                source=origins[0] if len(origins)==1 else origins,
                scope=f'{year} 年 368 鄉鎮市區出生、死亡登記，逐月加總。未核對遷移欄位。', checks=CHECKS,
                totals={k:sum(c.values()) for k,c in annual.items()}, inputs=inputs, hashes=hashes)


def reviewed(year, report):
    """Offline evidence for an exact release. Invalidate annual proof if any month changes."""
    months = manifest(year)
    if (report['inputs'].keys() != months.keys() or report['checks']!=CHECKS
            or date.fromisoformat(report['date']).year < year):
        return {}
    results = {}
    for month, source in months.items():
        proof = report['inputs'][month]
        key = f'TWVS{year}{month[-2:]}'
        if (proof['card']!=key or proof['rows']<=7000 or proof['checks']!=CHECKS
                or proof['source']!=PREFIX+source['dataset'] or proof['url']!=source['url']
                or proof['sha256']!=source['sha256']):
            continue
        if all(sha256(p.read_bytes()).hexdigest()==proof['hashes'][ext] for ext,p in paths(key).items()):
            results[key] = f'{year} 年 {int(month[-2:])} 月 368 鄉鎮市區出生、死亡登記，逐村里加總。'
    key = f'TWA{year}'
    if len(results)==12 and all(sha256(p.read_bytes()).hexdigest()==report['hashes'][ext] for ext,p in paths(key).items()):
        results[key] = report['scope']
    return results


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', nargs='?')
    parser.add_argument('--year',type=int,choices=YEARS,default=2025)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder,args.year),ensure_ascii=False,indent=2))
