"""Offline quality checks of published JSON and CSV tables; no third-party packages."""
from pathlib import Path
import csv,json,collections

ROOT=Path(__file__).resolve().parent

def load(path):
    return json.loads((ROOT/path).read_text(encoding='utf8'))

def test_tables():
    cards=load('index.json')
    inputs=load('inputs.json')
    months={f'{y}{m:02d}' for y in range(2018,2026) for m in range(1,13)}
    expected={f'TW{k}{m}' for m in months for k in ('MI','VS')}
    expected|={f'TWPD{y}' for y in range(2013,2026) if y not in [2015,2020,2025]}
    assert len(cards)==len(expected)==202 and {r['id'] for r in cards}==expected
    assert {p.stem for p in ROOT.glob('TW*.csv')}=={p.stem for p in ROOT.glob('TW*.json')}==expected
    totals=collections.Counter()
    reference=None
    for card in cards:
        uid=card['id']
        assert card['csv']==f'taiwan/{uid}.csv' and card['json']==f'taiwan/{uid}.json'
        assert card['source']=='https://data.gov.tw/dataset/'+inputs[card['inputs'][0]]['dataset']
        rows=load(uid+'.json')
        identities={r['name']:r['code'] for r in rows}
        if reference is None:reference=identities
        assert len(rows)==len(identities)==len(set(identities.values()))==card['count']==368
        assert identities==reference
        with (ROOT/(uid+'.csv')).open(encoding='utf-8-sig') as f:
            table=list(csv.DictReader(f))
        assert len(table)==len(rows)
        for row,flat in zip(rows,table):
            assert list(row)==card['fields'] and all(str(v)==flat[k] for k,v in row.items())
            assert flat['license']==card['license'] and flat['source']==card['source'] and flat['attribution']==card['credit']
            assert len(row['code'])==8 and row['code'].isdigit() and row['period']==card['period']
            assert uid[4:]==row['period'].replace('-','')
            if uid.startswith('TWMI'):
                assert row['move_in']-row['move_out']==row['net_moves']
                assert min(row['move_in'],row['move_out'])>=0
            if uid.startswith('TWVS'):
                assert row['births']-row['deaths']==row['natural_change']
                assert min(row['births'],row['deaths'])>=0
                for metric in ['births','deaths']:totals[uid[4:8],metric]+=row[metric]
            if uid.startswith('TWPD'):
                assert row['area_km2']>0 and abs(row['population']/row['area_km2']-row['density'])<=.500001
    audit=load('checks.json')
    assert len(audit)==12 and sum(x['matched'] for x in audit)==4416
    for claim in audit:assert totals[claim['year'],claim['field']]==claim['total']
    assert totals['2025','births']==107812 and totals['2025','deaths']==200268

if __name__=='__main__':
    test_tables()
    print('PASS 202 cards, 74336 township records, 4416 cross-table comparisons')
