"""Cross-check two different types of evidence. Run from a GeoTeachAI checkout."""
import csv
import hashlib
import io
import json
import re
import zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CENSUS = 'https://www.census.gov/newsroom/press-releases/2021/2020-census-apportionment-results.html'
METHOD = 'https://www.census.gov/newsroom/press-releases/2020/2020-demographic-analysis-estimates.html'
DA = 'https://www2.census.gov/programs-surveys/popest/tables/2020/2020-demographic-analysis-estimates/table-1.xlsx'
PES = 'https://www.census.gov/newsroom/press-releases/2022/2020-census-estimates-of-undercount-and-overcount.html'
MOI = 'https://statis.moi.gov.tw/micst/webMain.aspx?'


def read(file):
    return json.loads((ROOT / file).read_bytes())


def download(url):
    if url not in (CENSUS, METHOD, DA, PES) and not url.startswith(MOI):
        raise ValueError('未審查的來源')
    with urlopen(Request(url, headers={'User-Agent': 'GeoTeachAI/1.0 educational verification'}), timeout=30) as f:
        if f.geturl() != url:
            raise ValueError('原表網址已變動')
        data = f.read(2_000_001)
    if not data or len(data) > 2_000_000:
        raise ValueError('來源大小異常')
    return data


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def us(census, method, workbook):
    # Apportionment population includes some overseas residents. Only use the resident count.
    text = ' '.join(census.decode().split())
    counts = set(re.findall(r'resident population of the United States on April 1, 2020, was ([0-9,]+)\.', text))
    require(len(counts) == 1, '普查常住人口未確認')
    count = int(counts.pop().replace(',', ''))
    note = ' '.join(method.decode().split())
    require('independent measure of the population' in note and 'Medicare records' in note, '須重查方法')
    with zipfile.ZipFile(io.BytesIO(workbook)) as z:
        require(sum(f.file_size for f in z.infolist()) < 5_000_000, '表一格式改變')
        strings = [''.join(s.itertext()) for s in ElementTree.fromstring(z.read('xl/sharedStrings.xml'))]
        sheet = ElementTree.fromstring(z.read('xl/worksheets/sheet1.xml'))
        cells = {}
        for cell in sheet.findall('.//{*}c'):
            v = cell.findtext('{*}v')
            cells[cell.get('r')] = strings[int(v)] if cell.get('t') == 's' else v
    require(' '.join(cells['A1'].split()) == 'Table 1. Total U.S. Resident Population by Age, Sex, and Series: April 1, 2020 (In thousands)', '日期、範圍或單位變動')
    require([cells[x] for x in ['A4','C3','D3','E3']] == ['Total','Low','Middle','High'] and
            'December 2020 release' in cells['A266'], '欄位或版本變動')
    low, mid, high = (1000 * int(cells[x]) for x in ('C4','D4','E4'))
    require(0 < low < mid < high and count > 0, '人口資料異常')
    return dict(scope='美國 50 州及華盛頓特區常住人口', date='2020-04-01', unit='人',
                provenance='independent_estimate_same_publisher', independent_estimate=True,
                independent_second_enumeration=False, publisher='U.S. Census Bureau',
                sources=[CENSUS, METHOD, DA], table_sha256=digest(workbook),
                census=count, estimate=dict(low=low,middle=mid,high=high,precision_people=1000),
                census_minus_middle=count-mid, in_scenario_range=low <= count <= high,
                limit='獨立人口估計，非第二次普查。低中高為情境，非信賴區間。不得推論各州結果或直接認定漏計。')


def survey(page):
    text = ' '.join(page.decode().split())
    require('excluding people in group quarters' in text and 'people in Remote Alaska' in text
            and 'matching their records to the 2020 Census' in text, '抽樣母體或方法改變')
    m = re.search(r'net coverage error of (-?[0-9.]+)% .*?with a standard error of ([0-9.]+)% for the nation, which was not statistically different from zero', text)
    require(m is not None, '抽樣結果或顯著性改變')
    return dict(source=PES, date='2020-04-01', publisher='U.S. Census Bureau',
                provenance='independent_sample_linked_to_census', comparable_resident_total=False,
                scope='美國家戶人口，不含集體居住處所與阿拉斯加偏遠地區',
                net_coverage_error_percent=float(m[1]), standard_error_percentage_points=float(m[2]),
                significant=False, limit='另抽樣調查後與普查紀錄比對。母體不同，不能換算或補正全國常住人口。')


def aggregate(rows, year):
    require(len(rows) == len({r['code'] for r in rows}) == len({r['name'] for r in rows}) == 368, '鄉鎮重複或缺漏')
    out = {}
    for r in rows:
        require(r['period'] == year and re.fullmatch(r'\d{8}',r['code']), '年份或代碼不符')
        values = [r[k] for k in ('age0_14','age15_64','age65')]
        require(all(type(v) is int and v >= 0 for v in values) and sum(values) == r['population'], '分齡加總不符')
        total = out.setdefault(r['name'][:3], [0,0,0])
        for i, v in enumerate(values):
            total[i] += v
    require(len(out) == 22, '縣市數量不符')
    def ratio(n,d):
        require(d > 0, '分母不得為零')
        return str((Decimal(100 * n)/d).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
    return {name:[ratio(a+c,b),ratio(c,a)] for name,(a,b,c) in sorted(out.items())}


def check_csv(data, roc, expected):
    rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
    cols = [rows[0].index(k) for k in ('扶養比','老化指數')]
    for n, values in expected.items():
        for p in ('年/', '年 12月/'):
            hits = [[r[i] for i in cols] for r in rows[1:] if r and r[0] == f'{roc}{p} {n}']
            require(hits == [values], f'{roc}{p} {n} 勾稽失敗')


def taiwan(fetch=None):
    evidence = read('studio-tw/evidence.json')['sources']
    checks = []
    for y in range(2022,2026):
        yr, roc = str(y), y-1911
        data = (ROOT / f'library/data/ages/AGE{yr}.json').read_bytes()
        totals = aggregate(json.loads(data), yr)
        for i, code in enumerate(('TWDR','TWAI')):
            local = read(f'studio-tw/{code}{yr}.json')
            require(sorted(local) == [[n,yr,v[i]] for n,v in totals.items()], '本站縣市節錄不符')
        ref = evidence[f'14229-{roc}']
        if fetch:
            raw = fetch(ref['url'])
            check_csv(raw, roc, totals)
            require(digest(raw) == ref['sha256'], '原檔變動，需確認修訂內容')
        checks.append(dict(year=y, towns=368, counties=22, matched_values=44,
                           ages_sha256=digest(data), county_csv=ref))
    return dict(provenance='same_population_register', independent_estimate=False,
                sources=['https://data.gov.tw/dataset/77132','https://data.gov.tw/dataset/14229'],
                scope='臺灣年末戶籍人口', indicators=['扶養比','老化指數'], checks=checks,
                live_county_csv=bool(fetch),live_township_data=False,
                limit='戶政司分齡節錄與統計處年末比率同屬戶籍統計，只能驗證彙整及抄錄。')


if __name__ == '__main__':
    result = dict(us=us(download(CENSUS), download(METHOD), download(DA)), us_survey=survey(download(PES)), taiwan=taiwan(download))
    print(json.dumps(result, ensure_ascii=False, indent=2))
