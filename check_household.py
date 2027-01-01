"""Recalculate registration-year births and deaths from MOI monthly village reports."""
from collections import Counter
import csv, hashlib, io, json, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen


def audit(folder=None):
    months = json.loads(Path('guide/months-2025.json').read_text())
    assert list(months) == [f'114{i:02d}' for i in range(1, 13)]
    inputs = {}
    fields = {'births':'出生數', 'deaths':'死亡數'}
    totals = {k:Counter() for k in fields}
    for month, url in months.items():
        raw = (Path(folder)/month).read_bytes() if folder else urlopen(url, timeout=60).read()
        seen = set()
        for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            code = row['區域別代碼']
            assert row['統計年月'] == month and code and code not in seen
            seen.add(code)
            for key, col in fields.items():
                value = int(row[col])
                assert value >= 0 and value == int(row[col+'-男']) + int(row[col+'-女'])
                totals[key][row['區域別']] += value
        inputs[month] = dict(url=url, sha256=hashlib.sha256(raw).hexdigest(), rows=len(seen))
    files = {ext:Path('library/data/annual/TWA2025.'+ext).read_bytes() for ext in ['csv','json']}
    for rows in (json.loads(files['json']), list(csv.DictReader(io.StringIO(files['csv'].decode('utf-8-sig'))))):
        assert len(rows)==368
        for key, counts in totals.items():
            assert len(counts)==368 and dict(counts)=={v['name']:int(v[key]) for v in rows}
    return dict(date=datetime.now(timezone.utc).date().isoformat(), source='https://data.gov.tw/dataset/131138',
                scope='2025 年 368 鄉鎮市區出生、死亡登記，逐月加總。未核對遷移欄位。', checks=736,
                totals={k:sum(c.values()) for k,c in totals.items()}, inputs=inputs,
                hashes={k:hashlib.sha256(data).hexdigest() for k,data in files.items()})


if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),ensure_ascii=False,indent=2))
