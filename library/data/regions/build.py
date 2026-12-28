"""Reproduce published WDI aggregates from the same release as the world tables."""
import csv, hashlib, io, json, math, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = json.loads((HERE.parent/'world/provenance.json').read_text())
PROFILE = json.loads((HERE.parent/'profiles/REGIND.json').read_text())
METRICS = dict(zip(PROFILE['fields'][1:], PROFILE['labels'][1:]))
NAMES = {'AFE':'東部與南部非洲','AFW':'西部與中部非洲','EAS':'東亞及太平洋地區',
         'ECS':'歐洲與中亞','LCN':'拉丁美洲與加勒比海','MEA':'中東、北非、阿富汗及巴基斯坦',
         'NAC':'北美洲','SAS':'南亞','SSF':'撒哈拉以南非洲','WLD':'世界'}
YEARS = range(1990, 2025)
CREDIT = ('World Bank, World Development Indicators, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ '
          'https://data.worldbank.org/summary-terms-of-use 。GeoTeachAI 篩選年份、轉置並中文化。指標供稿方及彙總方法見 '
          'https://hch-stack.github.io/GeoTeachAI/library/data/regions/sources.json 。不暗示背書。')
NOTE = ('世銀官方彙總，依本版區域口徑。各指標權重和涵蓋可異，不可將各國比率直接平均。'
        '空白及 null 為缺值。都市定義因地而異，人均 GDP 採當年美元，未調整物價。')

def write(name, obj):
    (HERE/name).write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n', encoding='utf-8')

def read(z, name):
    with z.open(name+'.csv') as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'))

def value(text):
    text = text.strip()
    if not text:
        return None
    num = float(text)
    assert math.isfinite(num) and num >= 0
    return int(num) if num.is_integer() else num

def build(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == VERSION['sha256']
    assert len(METRICS) == 10
    with zipfile.ZipFile(path) as z:
        stamp = '-'.join(f'{n:02d}' for n in z.getinfo('WDICSV.csv').date_time[:3])
        zones = {r['Country Code']:r for r in read(z, 'WDICountry') if not r['Region'].strip() and r['Country Code'] in NAMES}
        assert zones.keys() == NAMES.keys()
        md = {}
        for spec in read(z, 'WDISeries'):
            key = spec['Series Code']
            if key in METRICS:
                assert key not in md and spec['License Type'] == 'CC BY-4.0' and spec['Periodicity'] == 'Annual'
                md[key] = {f:spec[f] for f in ('Indicator Name','Source','License Type','Aggregation method','Long definition')}
                assert all(md[key].values())
        assert md.keys() == METRICS.keys()
        table = {}
        for r in read(z, 'WDICSV'):
            zone, key = r['Country Code'], r['Indicator Code']
            if zone in zones and key in METRICS:
                assert (zone,key) not in table and r['Indicator Name'].strip() == md[key]['Indicator Name'].strip()
                table[zone,key] = {y:value(r[str(y)]) for y in YEARS}
    write('sources.json', dict(source=VERSION['source'], sha256=VERSION['sha256'], archive_date=stamp, credit=CREDIT, indicators=md))
    cards = []
    for zone,name in NAMES.items():
        key = 'ZONE-'+zone
        rows = [[y, *(table[zone,m][y] for m in METRICS)] for y in YEARS]
        limit = NOTE
        if zone in ('MEA','SAS'):
            limit += '世銀自 2025 年 7 月將阿富汗及巴基斯坦由南亞移入 MEA，跨版本比較須核對區域成員。'
        if zone in ('AFE','AFW','SSF','WLD'):
            limit += '世界涵蓋各區，AFE、AFW 與撒哈拉以南非洲範圍重疊，禁止重複加總。'
        card = dict(id=key, title=name+'（'+zone+'）｜區域人口、土地利用、電力與經濟', name=name, code=zone,
                    region=name, period='1990–2024', unit=PROFILE['unit'], source=VERSION['source'],
                    license=CREDIT, limit=limit, csv='regions/'+key+'.csv', json='regions/'+key+'.json', count=len(rows))
        cards.append(card)
        write(key+'.json', dict(**card, english=zones[zone]['Table Name'], notes=zones[zone]['Special Notes'],
                                version=stamp, fields=['year',*METRICS], labels=['年份',*METRICS.values()], rows=rows))
        with (HERE/(key+'.csv')).open('w', encoding='utf-8-sig', newline='') as stream:
            out = csv.writer(stream)
            out.writerow(['世銀區域','代碼','年份',*METRICS.values(),'WDI 壓縮檔日期','原始來源','權利與修改','使用限制'])
            out.writerows([[name,zone,*r,stamp,VERSION['source'],CREDIT,limit] for r in rows])
    write('index.json', cards)
    print(len(cards), 'regional series tables')

if __name__ == '__main__':
    build(Path(sys.argv[1]))
