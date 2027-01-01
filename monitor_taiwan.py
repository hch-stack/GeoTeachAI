"""每週下載三份臺灣公開原表，逐欄核對已收錄期間。只寫巡檢報告。"""
from monitor_retry import retry_read, describe
import csv
import hashlib
import io
import json
import re
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from errno import ENETUNREACH, EHOSTUNREACH, ENETDOWN
from html.parser import HTMLParser
from pathlib import Path
from socket import gaierror, EAI_AGAIN
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


RAIN_URL = ('https://data.taipei/api/dataset/2de42464-c956-4442-8771-12e8a0ec7742/'
            'resource/2950f91d-e01c-43e2-a349-56ff4e0a2323/download')
MOI_FIELDS = ('2025 年底人口（人）', '2025 面積（平方公里）', '2025 人口密度（人／平方公里）')
FARM_QUERY = 'https://agr.afa.gov.tw/afa/pgcropcity.jsp?accountingyear=114&item=03&crop=601'
FARM_PAGE = FARM_QUERY + '&isPrint=&city=00'
FARM_EXPORT = FARM_QUERY + '&city=00&isPrint=Y'
RECENT = '近期紀錄覆核（非當次直連）'
FARM_FIELDS = ('2025 香蕉種植面積（公頃）', '2025 香蕉收量（公斤）')


def read(path):
    return json.loads(Path(path).read_bytes())


class SourceError(ValueError):
    """可在報告直接列出的檢核訊息。"""


def _download(url):
    origin = urlsplit(url)
    if origin.scheme != 'https' or origin.netloc not in ('opdadm.moi.gov.tw', 'agr.afa.gov.tw', 'data.taipei'):
        raise SourceError('請確認原表的官方網址')
    request = Request(url, headers={
        'User-Agent': 'GeoTeachAI-DataCheck/1.0 (+https://github.com/hch-stack/GeoTeachAI)'})
    limit = 8 * 1024 * 1024
    with urlopen(request, timeout=45) as response:
        target = urlsplit(response.url)
        if response.status != 200 or target.scheme != 'https' or target.netloc != origin.netloc:
            raise SourceError('下載回應異常')
        raw = response.read(limit + 1)
    if not raw or len(raw) > limit:
        raise SourceError('檔案大小異常')
    return raw


def download(url, *, retry=True):
    return retry_read(_download)(url) if retry else _download(url)


def number(value):
    if value is None or value.strip() in ('', '…', '--'):
        return None
    if not re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?', value):
        raise SourceError('數值格式異常')
    return Decimal(value.replace(',', ''))


def population(raw):
    rows = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    if next(rows) != ['statistic_yyy', 'site_id', 'people_total', 'area', 'population_density']:
        raise SourceError('戶政司欄位改變')
    if next(rows) != ['統計年', '區域別', '年底人口數', '土地面積', '人口密度']:
        raise SourceError('戶政司欄名改變')
    for year, name, people, area, density in rows:
        if year != '114':
            raise SourceError('戶政司年度改變')
        if name in ('東沙群島', '南沙群島') and number(people) is None:
            continue
        for field, value in zip(MOI_FIELDS, (people, area, density)):
            yield (name, field), number(value)


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.rows.append([])
        elif tag == 'td':
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == 'td':
            self.rows[-1].append(''.join(''.join(self.cell).split()))
            self.cell = None


def bananas(raw):
    parser = Table()
    parser.feed(raw.decode('utf-8-sig'))
    parser.close()
    rows = parser.rows
    if ['年度：114', '期作：全年作', '作物：香蕉', '縣市：全部'] not in rows:
        raise SourceError('農糧署年期或品項改變')
    start = rows.index(['縣市名稱', '種植面積', '結實面積', '每公頃收量', '收量'])
    if rows[start + 1] != ['公頃', '公頃', '公斤', '公斤']:
        raise SourceError('農糧署單位改變')
    for name, area, _, _, kg in rows[start + 2:]:
        # 原表「合計」比逐列相加多 1 公斤，不併入縣市觀測值。
        if name == '合計':
            continue
        for field, value in zip(FARM_FIELDS, (area, kg)):
            yield (name.replace('台', '臺'), field), number(value)


def days(name, ym, values):
    for day, value in enumerate(values, 1):
        yield (name, f"{ym}-{day:02} 雨量（毫米）"), value


def rainfall(raw):
    rows = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    if next(rows)[:33] != ['站名', '年月'] + [f'{day}日雨量' for day in range(1, 32)]:
        raise SourceError('臺北市雨量欄位改變')
    for name, ym, *values in rows:
        if len(ym) != 6 or not '201801' <= ym <= '202512':
            continue
        count = monthrange(int(ym[:4]), int(ym[4:]))[1]
        if len(values) < 31 or any(v not in ('0', '') for v in values[count:31]):
            raise SourceError('臺北市雨量日數異常')
        # 依 weather31.py，故障、雨跡和未觀測皆無精確數值，零雨量照錄。
        values = [None if v in ('X', 'T') else number(v) for v in values[:count]]
        yield from days(name, ym[:4] + '-' + ym[4:], values)


def baseline(key):
    if key == '160487':
        for site in read('spatial/weather31-taipei.json')['sites']:
            for month in site['months']:
                values = (Decimal(str(v)) if v is not None else None for v in month['daily_mm'])
                yield from days(site['name'], month['month'], values)
        return
    fields = MOI_FIELDS if key == 'T36114' else FARM_FIELDS
    table = read(f'api/{key}.json')
    with Path(f'samples/{key}.csv').open(encoding='utf-8-sig', newline='') as file:
        rows = csv.reader(file)
        next(rows)
        if table != [row[:4] for row in rows]:
            raise SourceError('站內 CSV 與 API 數值表不一致')
    for row in table:
        for field, value in zip(fields, row[-len(fields):]):
            yield (row[0], field), number(value)


def index(pairs):
    values = {}
    for key, value in pairs:
        if key in values or not re.fullmatch(r'[\w()（）]+', key[0]):
            raise SourceError('地區或測站名稱異常，或同一觀測重複列出')
        values[key] = value
    if not values:
        raise SourceError('指定期間沒有資料')
    return values


def differences(key, url, expected, actual):
    for place, item in sorted(expected.keys() | actual.keys()):
        cell = place, item
        if cell not in expected:
            status = '新增紀錄'
        elif cell not in actual:
            status = '缺列'
        elif actual[cell] == expected[cell]:
            continue
        else:
            status = '缺值' if actual[cell] is None else '數值改變'
        yield [status, key, url, place, item, expected.get(cell), actual.get(cell)]


def sources():
    farm = read('api/crop-audit.json')['reports']['601county']
    return [
        ('T36114', read('api/cards.json')['T36114']['links'][1], population),
        ('FARM601C', farm['post'] + '?' + urlencode(farm['params']), bananas),
        ('160487', RAIN_URL, rainfall),
    ]


def network_failure(exc):
    # Exclude HTTP responses, TLS errors, permanent DNS failures and local I/O.
    if isinstance(exc, HTTPError):
        return False
    reason = exc.reason if isinstance(exc, URLError) else exc
    return (isinstance(reason, (ConnectionError, TimeoutError))
            or isinstance(reason, gaierror) and reason.errno == EAI_AGAIN
            or isinstance(reason, OSError) and reason.errno in
            (ENETUNREACH, EHOSTUNREACH, ENETDOWN))


def recent_farm(entry, expected, now):
    """Bind the last reviewed live result to this exact release. Never renew it here."""
    audit = read('api/crop-audit.json')
    source = audit['reports']['601county']
    records = [r for r in read('guide/checks.json') if r['id'] == 'FARM601C']
    if len(records) != 1:
        raise SourceError('農糧署查核紀錄缺漏或重複')
    record = records[0]
    checked = datetime.fromisoformat(record['checked_at'])
    expires = checked + timedelta(days=7)
    if not checked.tzinfo or not checked <= now < expires:
        raise SourceError('農糧署查核紀錄已逾七日或時間異常')
    if not (entry['url'] == record['url'] == FARM_PAGE
            and record['file'] == entry['file'] == 'samples/FARM601C.csv'
            and record['local_sha256'] == entry['local_sha256'] == audit['csv_sha256']['FARM601C']
            and re.fullmatch('[0-9a-f]{64}', record['sha256'])
            and record['sha256'] == source['sha256']
            and source['count'] * 2 == record['expected_numbers'] == len(expected) == 42
            and record['expected_nulls'] == 0 and None not in expected.values()
            and record['status'] == '一致' and record['differences'] == 0):
        raise SourceError('農糧署查核紀錄與本版不符')
    entry.update(status=RECENT, attempted_at=entry.pop('checked_at'),
                 prior_check=dict(file='guide/checks.json', checked_at=record['checked_at'],
                                  expires_at=expires.isoformat(), sha256=record['sha256'],
                                  expected_numbers=42, expected_nulls=0))
    note = (f"查詢頁與下載版直連失敗 {'、'.join(entry['network_errors'].values())}。前次核對 {record['checked_at']}，"
            f"七日效期至 {expires.isoformat()}，本次未取得原表")
    print('::warning::FARM601C', RECENT, note)
    return [RECENT, 'FARM601C', FARM_PAGE, '', '原表與本站檔案雜湊紀錄', '', note]


@retry_read
def farm_read(entry):
    # Retry once with the same county table in download format on transport failure.
    # A prior HTTP or TLS response must never qualify for the offline check.
    url = FARM_EXPORT if FARM_PAGE in entry.get('network_errors', {}) else FARM_PAGE
    entry['last_attempt_url'] = url
    try:
        raw = download(url, retry=False)
    except OSError as exc:
        if network_failure(exc):
            entry.setdefault('network_errors', {})[url] = describe(exc)
            print('FARM601C 無法連線', url, describe(exc))
            if not isinstance(exc, URLError):
                raise URLError(exc) from exc
        raise
    if url == FARM_EXPORT:
        entry.update(url=url, source='農糧署當次下載版')
        print('::warning::FARM601C 查詢頁無法連線，已取得農糧署當次下載版')
    return raw


def check_taiwan(out, *, allow_recent=False):
    rows, audit = [], []
    for key, url, parse in sources():
        entry = dict(id=key, url=url, checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        audit.append(entry)
        try:
            local = 'spatial/weather31-taipei.json' if key == '160487' else f'samples/{key}.csv'
            entry.update(file=local, local_sha256=hashlib.sha256(Path(local).read_bytes()).hexdigest())
            expected = index(baseline(key))
            if key == 'FARM601C' and url == FARM_PAGE:
                try:
                    raw = farm_read(entry)
                except OSError:
                    if not allow_recent or FARM_EXPORT not in entry.get('network_errors', {}):
                        raise
                    rows.append(recent_farm(entry, expected, datetime.now(timezone.utc)))
                    continue
                url = entry['url']
            else:
                raw = download(url)
            entry['sha256'] = hashlib.sha256(raw).hexdigest()
            actual = index(parse(raw))
            changes = list(differences(key, url, expected, actual))
            missing = sum(v is None for v in expected.values())
            entry.update(expected_numbers=len(expected) - missing, expected_nulls=missing,
                         differences=len(changes), status='待複核' if changes else '一致')
            rows.extend(changes or [['一致', key, url, '', f'數值筆數（另有 {missing} 個缺值）',
                                     len(expected) - missing, len(actual) - missing]])
            print(key, entry['status'], '原表 SHA-256', entry['sha256'],
                  '站內數值', len(expected) - missing, '缺值', missing, '差異', len(changes))
        except Exception as exc:
            # 單一原站無法讀取時，其餘來源仍繼續檢查。
            error = describe(exc)
            if isinstance(exc, SourceError):
                error = str(exc)
            entry.update(status='資料讀取失敗', error=error)
            rows.append([entry['status'], key, entry.get('last_attempt_url', url), '', '', '', error])
    (out / 'taiwan.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n',
                                     encoding='utf-8')
    return rows
