"""Aggregate 24 monthly MOI tables per year; no dependencies."""
import csv, json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent
CREDIT = '內政部戶政司，GeoTeachAI 按登記年合計十二個月，各區對照 2025 年界線。'
LICENSE = '政府資料開放授權條款第1版 https://data.gov.tw/license'
NOTE = ('出生與死亡按登記年，可能跨事件年。自然增減為出生減死亡，淨遷移為遷入減遷出。'
        '遷入含初設戶籍，未計另列住址變更與行政區域調整。可重複登記，不能視為不重複人數、實住人口變化或比率。')
def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def save(name, obj):
    (ROOT/name).write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf8')

def build():
    names = {code:name for code,name,*_ in read(DATA.parents[1]/'geo/town.json')}
    assert len(names) == 368
    monthly = {c['id']:c for c in read(DATA/'taiwan/index.json')}
    cards = []
    for year in range(2018, 2026):
        uid = f'TWA{year}'
        period = str(year)
        totals = {code:Counter() for code in names}
        keys, sources = [], []
        for series, fields in [('VS', ('births','deaths')), ('MI', ('move_in','move_out'))]:
            for m in range(1, 13):
                card = monthly[f'TW{series}{year}{m:02d}']
                assert card['period'] == f'{year}-{m:02d}' and card['license'] == LICENSE
                keys.extend(card['inputs'])
                for source in card['sources']:
                    if source not in sources:
                        sources.append(source)
                values = read(DATA/card['json'])
                assert len(values) == 368 and {r['code']:r['name'] for r in values} == names
                for r in values:
                    assert r['period'] == card['period']
                    for k in fields:
                        assert type(r[k]) is int and r[k] >= 0
                        totals[r['code']][k] += r[k]
        assert len(keys) == len(set(keys)) == 24
        rows = []
        for code,t in sorted(totals.items()):
            rows.append(dict(name=names[code], code=code, period=period,
                             births=t['births'], deaths=t['deaths'], natural_change=t['births']-t['deaths'],
                             move_in=t['move_in'], move_out=t['move_out'], net_moves=t['move_in']-t['move_out']))
        save(uid+'.json',rows)
        cols = list(rows[0])
        with (ROOT/(uid+'.csv')).open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=cols+['attribution','source','license'],lineterminator='\n')
            writer.writeheader()
            for r in rows:
                writer.writerow(dict(**r, attribution=CREDIT, source=' '.join(sources), license=LICENSE))
        cards.append(dict(id=uid, title=period+' 年臺灣鄉鎮市區全年出生、死亡、自然增減與戶籍遷入、遷出、淨遷移',
                          region='臺灣', period=period, unit='人（全年登記數）', source=sources[0],sources=sources,
                          license=LICENSE,credit=CREDIT,limit=NOTE,csv='annual/'+uid+'.csv',json='annual/'+uid+'.json',
                          count=len(rows),inputs=keys,fields=cols))
    save('index.json',cards)
if __name__ == '__main__':
    build()
