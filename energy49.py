"""Recheck the held WDI electricity series. Run at repo root, never on site build."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import check_wdi48 as wb

OUT = Path('guide/energy49.json')
KH, SHARE, TOTAL, HYDRO = CODES = ('EG.ELC.RNWX.KH', 'EG.ELC.RNWX.ZS',
                                  'EG.ELC.RNEW.ZS', 'EG.ELC.HYRO.ZS')
EU = ('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
      'nrg_bal_peh?unit=GWH&nrg_bal=GEP')
FUELS = ('TOTAL', 'RA000', 'RA100', 'RA130')
PP = Decimal('1e-12')  # Percentage points. Never applied to kWh.
MILLION = Decimal(1000000)


def rows(z, name):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))


def snapshot():
    """Read the four local CSV/JSON pairs, keyed by economy and actual year."""
    data = {}
    for code in CODES:
        years, table = wb.local('WB-' + code)
        data[code] = {(e, y): v for e, row in table.items() for y, v in zip(years, row, strict=True)}
    return data


def check_negative(values):
    k, share, renew, hydro = values
    if None in values or not (k < 0 and share < 0 and renew < hydro):
        raise ValueError('Missing evidence or inconsistent signs')
    error = abs(renew - hydro - share)
    if error > PP:
        raise ValueError('Share difference exceeds tolerance')
    return error


def match_eurostat(d, geo, year, raw_wdi):
    # JSON-stat orders observations with the last dimension varying fastest.
    def read(fuel):
        key = dict(freq='A', nrg_bal='GEP', siec=fuel, unit='GWH', geo=geo, time=year)
        i = 0
        for dim, size in zip(d['id'], d['size'], strict=True):
            i = i * size + d['dimension'][dim]['category']['index'][key[dim]]
        if d.get('status', {}).get(str(i)):
            raise ValueError(f'Review Eurostat flags for {geo}, {year}, {fuel}')
        value = d['value'].get(str(i))
        return str(value) if value is not None else None

    if geo not in d['dimension']['geo']['category']['index']:
        return {'status': 'outside'}
    raw = {f: read(f) for f in FUELS}
    result = dict(geo=geo, GWh=raw, status='missing')
    if None not in raw.values():
        total, renew, hydro, pump = map(Decimal, raw.values())
        residual = renew - hydro - pump
        result.update(residual_GWh=str(residual),
                      status='exact' if residual * MILLION == Decimal(raw_wdi[KH]) else 'different')
        if total > 0:
            errors = [abs(100 * numerator / total - Decimal(raw_wdi[code]))
                      for code, numerator in [(TOTAL, renew), (HYDRO, hydro + pump)]]
            result['max_share_error_pp'] = str(max(errors))
            result['shares_match'] = max(errors) <= PP
    return result


def audit(path, euro):
    previous = json.loads(Path(wb.AUDIT).read_text())
    if wb.sha(path) != previous['archive_sha256']:
        raise ValueError('Expected the WDI archive used for stage 48')
    data = snapshot()
    years = sorted({y for e, y in data[KH]})
    d = json.loads(euro, parse_float=Decimal)
    if (set(d['id']) != {'freq', 'nrg_bal', 'siec', 'unit', 'geo', 'time'}
            or sorted(d['dimension']['time']['category']['index']) != years
            or d['dimension']['nrg_bal']['category']['index'] != {'GEP': 0}
            or d['dimension']['unit']['category']['index'] != {'GWH': 0}):
        raise ValueError('Unexpected Eurostat dimensions, years, balance or unit')
    cases, all_errors, codes = [], [], set()
    seen = set()
    with ZipFile(path) as z:
        geo = {r['Country Code']: r['2-alpha code'] for r in rows(z, 'WDICountry.csv')}
        geo.update(GRC='EL', GBR='UK')
        source = {r['Series Code']: r['Source'] for r in rows(z, 'WDISeries.csv')
                  if r['Series Code'] in CODES}
        table = {}
        for r in rows(z, 'WDICSV.csv'):
            code, e = r['Indicator Code'], r['Country Code']
            if code not in CODES:
                continue
            if (code, e) in table:
                raise ValueError('Duplicate WDI row')
            table[code, e] = r
        for code in CODES:
            for (e, y), value in data[code].items():
                raw = table[code, e][y]
                if value != (Decimal(raw) if raw else None):
                    raise ValueError(f'WDI mismatch {code} {e} {y}')
        for (code, e), row in sorted(table.items()):
            if code != KH:
                continue
            for y, value in row.items():
                if not y.isdigit() or not value or Decimal(value) >= 0:
                    continue
                raw = {c: table[c, e][y] for c in CODES}
                error = check_negative([Decimal(v) if v else None for v in raw.values()])
                codes.add(e)
                all_errors.append(error)
                if (e, y) in data[KH]:
                    seen.add((e, y))
                    cases.append(dict(economy=e, year=y, wdi=raw, error_pp=str(error),
                                      eurostat=match_eurostat(d, geo[e], y, raw)))
        notes = {}
        for member in ('WDIcountry-series.csv', 'WDIseries-time.csv', 'WDIfootnote.csv'):
            notes[member] = {c: [] for c in CODES}
            for r in rows(z, member):
                if r['SeriesCode'] not in CODES:
                    continue
                if any(r.get('CountryCode', e) == e and r.get('Year', 'YR'+y) == 'YR'+y
                       for e, y in seen):
                    notes[member][r['SeriesCode']].append(r)
    if seen != {key for key, value in data[SHARE].items() if value is not None and value < 0}:
        raise ValueError('Check coverage of negative non-hydro shares')
    return dict(id='WB-' + KH, decision='暫緩製圖', upstream_cause_confirmed=False,
                wdi=dict(url=wb.SOURCE, sha256=previous['archive_sha256'],
                         member_date=previous['member_date'], sources=source,
                         matching_notes=notes, tolerance_pp=str(PP),
                         archive_including_aggregates=dict(negative_cells=len(all_errors),
                             codes=len(codes), max_error_pp=str(max(all_errors)))),
                eurostat=dict(url=EU + ''.join('&time=' + y for y in years),
                              sha256=hashlib.sha256(euro).hexdigest(), updated=d['updated'],
                              labels={f: d['dimension']['siec']['category']['label'][f] for f in FUELS},
                              amount_and_shares_match=sum(x['eurostat']['status'] == 'exact' and
                                  x['eurostat'].get('shares_match', False) for x in cases),
                              counts=Counter(x['eurostat']['status'] for x in cases)),
                local=dict(years=years, economies=len({e for e,y in data[KH]}),
                           nonempty=sum(v is not None for v in data[KH].values()),
                           negative_economies=len({e for e,y in seen}), negative_cells=len(seen),
                           by_year=dict(sorted(Counter(y for e,y in seen).items())),
                           max_error_pp=str(max(Decimal(x['error_pp']) for x in cases))),
                cases=cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('--eurostat', type=Path, help='Offline Eurostat JSON-stat response')
    args = parser.parse_args()
    if args.eurostat:
        blob = args.eurostat.read_bytes()
    else:
        years, _ = wb.local('WB-' + KH)
        with urlopen(EU + ''.join('&time=' + y for y in years), timeout=60) as response:
            blob = response.read()
    result = audit(args.archive, blob)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result['local'], result['eurostat']['counts'])
