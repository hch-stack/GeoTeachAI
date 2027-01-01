"""Cross-source samples for WDI. Offline by default. Never modifies quality grades."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

import check_wdi48 as wdi

AUDIT = Path('guide/cross49.json')
EU = dict(BE='BEL', CZ='CZE', DE='DEU', ES='ESP', FI='FIN', FR='FRA', SE='SWE')
WHO = [*EU.values(), 'USA', 'BRA', 'ZAF', 'CHN', 'IND', 'JPN', 'KOR']
EU_API = 'https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/'
SOURCES = {
    'census': ('美國普查局 2025 版居民人口推計',
               'https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/national/asrh/nc-est2025-agesex-res.csv'),
    'apro_cpsh1': ('Eurostat 歐盟標準含水率作物統計', EU_API+'apro_cpsh1?format=TSV&compressed=true'),
    'nrg_bal_peh': ('Eurostat 按燃料別發電統計', EU_API+'nrg_bal_peh?format=TSV&compressed=true'),
    'eia': ('美國能源資訊署 Monthly Energy Review 7.2a',
            'https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.02A'),
    'env_air_gge': ('歐洲環境署排放清冊（Eurostat 發布）', EU_API+'env_air_gge?format=TSV&compressed=true'),
    'who': ('WHO Global Health Observatory SDGPM25', 'https://ghoapi.azureedge.net/api/SDGPM25'),
}
FOOD = 'WDI 採 FAO。Eurostat 和 FAO 可能使用同一國家申報。'
POWER = 'WDI 採 IEA。Eurostat 與 IEA 可能共用聯合能源問卷。'
# One tuple per indicator, including the raw series in operand order.
SPECS = {
    'WB-SP.POP.TOTL': ('人口', '人', 'census', ['999'], 'value',
        '可能同源', 'WDI 列各國統計機關為來源之一。美國 7 月 1 日居民人口對照年中人口。'),
    'WB-SP.POP.65UP.TO.ZS': ('人口', '%', 'census', [*map(str, range(65, 101)), '999'], 'share',
        '另行估算', '美國 7 月 1 日 65 歲以上居民（100 含以上）占全體。WDI 採聯合國 WPP，可能共用普查基礎。'),
    'WB-AG.PRD.CREL.MT': ('農業', '公噸', 'apro_cpsh1', ['A,C0000,HPRD_HUMD_EU_THS_T'], 'thousand',
        '可能同源', FOOD+'穀粒收穫量含種子，歐盟標準含水率及作物分類可能有別。'),
    'WB-AG.LND.CREL.HA': ('農業', '公頃', 'apro_cpsh1', ['A,C0000,AR_THS_HA'], 'thousand',
        '可能同源', FOOD+'穀物面積可能因播種與收穫面積、作物分類而異。'),
    'WB-EG.ELC.NUCL.ZS': ('能源', '%', 'nrg_bal_peh', ['A,GEP,N900H,GWH', 'A,GEP,TOTAL,GWH'], 'share',
        '可能同源', POWER+'核能毛發電量占全部毛發電量，兩者均為 GWh。'),
    'WB-EG.ELC.NGAS.ZS': ('能源', '%', 'eia', ['NGETPUS', 'ELETPUS'], 'share',
        '口徑不同', '美國天然氣淨發電占總淨發電，兩者均為百萬度。與 WDI 的 IEA 發電口徑未對齊，可能共用國家統計，僅並列。'),
    'WB-EN.GHG.CO2.MT.CE.AR5': ('環境', '百萬公噸 CO₂e', 'env_air_gge', ['A,THS_T,CO2,TOTX4_MEMO'], 'kilo',
        '另行估算', '國家清冊與 WDI 的 EDGAR／IEA 估算均排除土地利用、土地利用變遷與林業。清冊另排除備忘項目，地域邊界可能有別，也可能共用能源統計。'),
    'WB-EN.ATM.PM25.MC.M3': ('環境', 'μg/m³', 'who', ['RESIDENCEAREATYPE_TOTL'], 'value',
        '另行估算', 'WHO 全國城鄉合計年均 PM2.5 推估對照 WDI 的 GBD 2023 人口加權暴露值。模型與權重可能不同，也可能共用測站或衛星資料。'),
}
DIMENSIONS = {
    'apro_cpsh1': 'freq,crops,strucpro,geo',
    'nrg_bal_peh': 'freq,nrg_bal,siec,unit,geo',
    'env_air_gge': 'freq,unit,airpol,src_crf,geo',
}
FORMULAS = dict(value='原值', thousand='千單位 × 1000', kilo='千公噸 CO₂ ÷ 1000',
                share='分母為最後一欄，前面各欄加總 ÷ 分母 × 100')


def sample(source):
    economies = EU.values() if source in DIMENSIONS else WHO if source == 'who' else ['USA']
    end = {'who': 2023, 'census': 2025}.get(source, 2024)
    return [(iso, str(y)) for iso in economies for y in range(2020, end+1)]


def extract(source, raw):
    """Only accept the specified series, frequencies, geographies and dates."""
    series = {s for spec in SPECS.values() if spec[2] == source for s in spec[3]}
    if source == 'census':
        series.update(map(str, range(65)))  # Validate that ages 0–100+ add to all ages.
    cells = {(iso, y, s): None for iso, y in sample(source) for s in series}

    def put(iso, year, field, value):
        key = (iso, year, field)
        if key in cells:
            if cells[key] is not None or not isinstance(value, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value):
                raise ValueError(('Duplicate, flagged or invalid cell', key, value))
            cells[key] = value

    if source in DIMENSIONS:
        table = csv.reader(io.StringIO(gzip.decompress(raw).decode('utf-8-sig')), delimiter='\t')
        dim, *header = next(table)
        if dim != DIMENSIONS[source]+r'\TIME_PERIOD':
            raise ValueError(dim)
        for key, *row in table:
            field, country = key.rsplit(',', 1)
            if country in EU and field in series:
                for year, value in zip(header, row, strict=True):
                    put(EU[country], year.strip(), field, value.strip())
    elif source == 'who':
        for r in json.loads(raw, parse_float=str, parse_int=str)['value']:
            if (r['IndicatorCode'], r['SpatialDimType'], r['TimeDimType'], r['Dim1Type'], r['Dim2'], r['Dim3']) == (
                    'SDGPM25', 'COUNTRY', 'YEAR', 'RESIDENCEAREATYPE', None, None):
                put(r['SpatialDim'], r['TimeDim'], r['Dim1'], r['NumericValue'])
    else:
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            if source == 'census' and r['SEX'] == '0':
                for iso, year in sample(source):
                    put(iso, year, r['AGE'], r['POPESTIMATE'+year])
            if source == 'eia' and r['YYYYMM'].endswith('13') and r['Unit'] == 'Million Kilowatthours':
                put('USA', r['YYYYMM'][:4], r['MSN'], r['Value'])
    if None in cells.values():
        raise ValueError('Incomplete sample '+source)
    if source == 'census':
        for iso, year in sample(source):
            total = sum(int(cells[iso, year, str(i)]) for i in range(101))
            if total != int(cells[iso, year, '999']):
                raise ValueError('Inconsistent age totals '+year)
    return cells


def normalize(method, values):
    numbers = [Decimal(v) for v in values]
    if any(not v.is_finite() or v < 0 for v in numbers):
        raise ValueError(values)
    if method == 'share':
        total = numbers.pop()
        if not total or sum(numbers) > total:
            raise ValueError(values)
        return sum(numbers)*100/total
    return numbers[0]*{'value': 1, 'thousand': 1000, 'kilo': Decimal('0.001')}[method]


def report(when, sources, inputs):
    audit = json.loads(Path(wdi.AUDIT).read_text())
    cards = {}
    for key, (topic, unit, src, fields, method, lineage, scope) in SPECS.items():
        record = audit['cards'][key]
        if not wdi.passed(key, record):
            raise ValueError('WDI snapshot changed '+key)
        years, data = wdi.local(key)
        packet = json.loads(wdi.paths(key)[1].read_text())
        rows = []
        for iso, year in sample(src):
            raw = inputs[key, iso, year]
            if len(raw) != len(fields) or not all(isinstance(x, str) for x in raw):
                raise ValueError((key, iso, year))
            a = data[iso][years.index(year)]
            b = normalize(method, raw)
            status = ('wdi_blank' if a is None else 'incompatible' if lineage == '口徑不同'
                      else 'equal' if a == b else 'different')
            rows.append(dict(economy=iso, year=year, inputs=raw, wdi=str(a) if a is not None else None,
                             external=str(b), status=status,
                             delta=str(b-a) if status in ('equal', 'different') else None))
        cards[key] = dict(topic=topic, unit=unit, source=src, fields=fields, formula=FORMULAS[method],
                          lineage=lineage, scope=scope, wdi_source=packet['source'], wdi_credit=packet['credit'],
                          wdi_sha256=record['csv_sha256'], rows=rows)
    return dict(date=when, sources=sources, cards=cards, independent_confirmed=0,
                limit='抽樣對照，未證實兩個獨立觀測來源，不調整查證等級。delta 為外部值減 WDI，百分比相減用百分點。')


def fetch():
    sources, inputs = {}, {}
    for source, (label, url) in SOURCES.items():
        with urlopen(url, timeout=90) as response:
            raw = response.read()
        sources[source] = dict(label=label, url=url, sha256=hashlib.sha256(raw).hexdigest())
        cells = extract(source, raw)
        for key, spec in SPECS.items():
            if spec[2] == source:
                for iso, year in sample(source):
                    inputs[key, iso, year] = [cells[iso, year, s] for s in spec[3]]
    return report(datetime.now(timezone.utc).date().isoformat(), sources, inputs)


def load(path=AUDIT):
    """Recompute the comparisons from the archived inputs, without network access."""
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    date.fromisoformat(d['date'])
    if set(d['sources']) != set(SOURCES):
        raise ValueError('Unexpected sources')
    for source, (label, url) in SOURCES.items():
        item = d['sources'][source]
        if (item['label'], item['url']) != (label, url) or not re.fullmatch('[0-9a-f]{64}', item['sha256']):
            raise ValueError(source)
    inputs = {(k, r['economy'], r['year']): r['inputs'] for k, v in d['cards'].items() for r in v['rows']}
    if report(d['date'], d['sources'], inputs) != d:
        raise ValueError('Review the cross-source sample')
    return d


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='Print a new candidate JSON to stdout for manual review')
    if parser.parse_args().fetch:
        print(json.dumps(fetch(), ensure_ascii=False, indent=2))
    else:
        from collections import Counter
        for key, card in load()['cards'].items():
            print(key, card['lineage'], dict(Counter(r['status'] for r in card['rows'])))
