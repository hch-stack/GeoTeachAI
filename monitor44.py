"""Read-only weekly checks of the 2025 rice cards and CWA station normals."""
import csv
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

from monitor_retry import describe, retry_read
from monitor_taiwan import Table, SourceError, differences, download, index, number, read

RICE = ('稉稻', '硬秈稻', '軟秈稻', '稉糯稻', '秈糯稻', '陸稻')
RICE_FIELDS = ['實際種植面積', '收穫面積', '無收穫面積', '稻穀總產量', '稻穀單位產量', '糙米總產量', '糙米單位產量']
AFA = 'https://agr.afa.gov.tw/afa/'
CWA = 'https://www.cwa.gov.tw/V8/C/C/Statistics/MonthlyMean/MOD/Taiwan_'
NORMALS = {
    'tx': ('氣溫_攝氏', '氣溫', '攝氏度'),
    'precp': ('降水量_毫米', '降水量', '毫米'),
    'precpday': ('雨日_天', '降水量>=0.1mm日數', '天'),
    'ws': ('風速_公尺每秒', '風速', '公尺/秒'),
}
MONTHS = [f'{i}月' for i in range(1, 13)] + ['年值']


def rice_table(raw, crop, town):
    table = Table()
    table.feed(raw.decode('utf-8-sig'))
    table.close()
    conditions = ['年度：114', '期作：全年作', '作物：' + crop]
    conditions += ['縣市/鄉鎮：全部鄉鎮', '排序：由大到小'] if town else ['縣市：全部']
    heading = ['縣市鄉鎮名稱' if town else '縣市名稱', *RICE_FIELDS]
    if table.rows[1:4] != [conditions, heading, ['公頃'] * 3 + ['公斤'] * 4]:
        raise SourceError('稻作查詢條件、欄位或單位變更')
    # The source total is rounded separately. Only compare the individual districts.
    records = {}
    for place, area, _, _, kg, _, _, _ in table.rows[4:]:
        place = place.replace('台', '臺').replace('巿', '市')
        values = number(area), number(kg)
        if None in values or place in records:
            raise SourceError('稻作原表有缺值或重複地區')
        records[place] = values
    del records['合計']
    return records


def rice(card):
    town = card == 'FARMRICET'
    file = Path(f'samples/{card}.csv')
    with file.open(encoding='utf-8-sig', newline='') as f:
        header, *rows = csv.reader(f)
    if (header[:4] != ['行政區', '行政區代碼', '實際種植面積_公頃', '稻穀總產量_公斤']
            or len(rows) != (263 if town else 18)
            or any(r[4:7] != [card, '2025 年全年作', '公頃、公斤'] for r in rows)
            or [r[:4] for r in rows] != read('api/' + card + '.json')):
        raise SourceError('稻作站內資料範圍或欄位不符')
    expected = index(((r[0], header[i]), number(r[i])) for r in rows for i in (2, 3))
    path = 'pgricemeaqty_all.jsp' if town else 'pgricecity.jsp'
    query = '&desc_asc=desc' if town else '&city=00'
    totals = dict.fromkeys(expected, Decimal(0))
    places = {r[0] for r in rows}
    for i, crop in enumerate(RICE, 1):
        url = AFA + path + f'?accountingyear=114&item=&crop=C0{i}&isPrint=' + query
        raw = download(url)
        print(card, crop, url, sha256(raw).hexdigest())
        values = rice_table(raw, crop, town)
        if values.keys() != places:
            raise SourceError(crop + '行政區清單變更')
        for place, pair in values.items():
            for field, value in zip(header[2:4], pair):
                totals[place, field] += value
    return expected, totals


@retry_read
def fetch_normal(key):
    url = CWA + key + '.html'
    request = Request(url, headers={'User-Agent': 'GeoTeachAI-DataCheck/1.0 (+https://github.com/hch-stack/GeoTeachAI)'})
    with urlopen(request, timeout=45) as response:
        if response.status != 200 or response.url != url:
            raise SourceError('氣象署下載回應異常')
        raw = response.read(1024 * 1024 + 1)
        if not raw or len(raw) > 1024 * 1024:
            raise SourceError('氣象署檔案大小異常')
        return raw


class NormalTable(Table):
    """The station is a th, and the first tr specifies the series and unit."""
    def __init__(self):
        super().__init__()
        self.headers = []
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag == 'tr' and not self.rows:
            self.meta = dict(attrs)
        if tag in ('th', 'td'):
            self.headers.append(dict(attrs).get('headers'))
            tag = 'td'
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        super().handle_endtag('td' if tag == 'th' else tag)


def normal_cells(label, rows):
    for place, *values, period in rows:
        if len(values) != 13 or period != ('1992~2020' if place == '新竹' else '1991~2020'):
            raise SourceError('測站期間或月份數變更')
        for month, value in zip(MONTHS, values):
            n = Decimal(value)
            if not n.is_finite():
                raise SourceError('測站數值異常')
            yield (place, f'{period} {label} {month}'), n


def normal(key):
    label, title, unit = NORMALS[key]
    with Path('inquiry/normal.csv').open(encoding='utf-8-sig', newline='') as f:
        header, *rows = csv.reader(f)
    if header != ['站名', '指標', '期間', *MONTHS] or len(rows) != 100:
        raise SourceError('站內測站資料範圍或欄位不符')
    selected = [[p, *vs, period] for p, name, period, *vs in rows if name == label]
    raw = fetch_normal(key)
    print('C11', key, sha256(raw).hexdigest())
    table = NormalTable()
    table.feed(raw.decode('utf-8-sig'))
    table.close()
    fields = ['loc'] + [f'm{i}' for i in range(12)] + ['item', 'period']
    if (len(selected) != 25 or len(table.rows) != 25 or table.headers != fields * 25
            or [table.meta.get('data-' + k) for k in ('location', 'item', 'tabletitle', 'tableunit')]
            != ['台灣', key, title, unit]):
        raise SourceError('氣象署指標、單位、月份或站數變更')
    expected, actual = (index(normal_cells(label, r)) for r in (selected, table.rows))
    if expected.keys() != actual.keys():
        raise SourceError('測站名單變更')
    return expected, actual


def audit():
    report = []
    checks = [('FARMRICEC', AFA + 'pgricecity_cond.jsp', rice),
              ('FARMRICET', AFA + 'pgricemeaqty_all_cond.jsp', rice)]
    checks.extend((k, CWA + k + '.html', normal) for k in NORMALS)
    for key, url, check in checks:
        code = 'C11-' + key if key in NORMALS else key
        try:
            expected, actual = check(key)
            changes = list(differences(code, url, expected, actual))
            if changes:
                report.extend(['待複核', *row[1:]] for row in changes)
            else:
                report.append(['一致', code, url, '', '逐值核對筆數', len(expected), len(actual)])
        except Exception as exc:
            reason = str(exc) if isinstance(exc, SourceError) else describe(exc)
            report.append(['待複核', code, url, '', '原表重查未完成', '', reason])
    return report


if __name__ == '__main__':
    result = audit()
    for row in result:
        print(*row)
    raise SystemExit(int(any(row[0] != '一致' for row in result)))
