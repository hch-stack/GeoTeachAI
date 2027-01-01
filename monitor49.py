"""Fetch WDI once and stage review-only differences against audited snapshots."""
import argparse
import csv
import io
import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile

import check_wdi48 as wb
from monitor_retry import describe, retry_read

MIRROR = 'https://databankfiles.worldbank.org/public/ddpext_download/WDI_CSV.zip'
MAX_BYTES = 512 * 1024**2
MEMBER = 'WDICSV.csv'
FIELDS = ('exact', 'blank', 'added', 'missing', 'changed', 'precision', 'absent')
EXPECTED = 1181


class WorldBankRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if newurl != MIRROR:
            raise ValueError('世界銀行下載位置變更，請先確認新網址')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@retry_read
def download(path):
    request = Request(wb.SOURCE, headers={
        'User-Agent': 'GeoTeachAI-DataCheck/1.0 (+https://github.com/hch-stack/GeoTeachAI)'})
    with build_opener(WorldBankRedirect()).open(request, timeout=120) as response:
        if response.status != 200 or response.url not in (wb.SOURCE, MIRROR):
            raise ValueError('下載回應異常')
        size = response.headers.get('Content-Length')
        with path.open('wb') as out:
            while chunk := response.read(1024**2):
                if out.tell() + len(chunk) > MAX_BYTES:
                    raise ValueError('原檔超過大小上限')
                out.write(chunk)
            if size and out.tell() != int(size):
                raise ValueError('下載長度不符')
        return dict(url=response.url, last_modified=response.headers.get('Last-Modified'),
                    etag=response.headers.get('ETag'))


def snapshots(baseline):
    cards = baseline['cards']
    if (baseline['source'] != wb.SOURCE or baseline['member'] != MEMBER
            or len(cards) != EXPECTED or cards.keys() != wb.LABELS.keys()):
        raise ValueError('已審清單與指標範圍不符')
    pending = {}
    for key, card in cards.items():
        if not wb.passed(key, card):
            raise ValueError('本機資料與已審證據不符 ' + key)
        _, pending[key] = wb.local(key)
    return pending


def read_rows(reader, baseline, pending):
    """Preserve old and candidate values, including precision-only changes."""
    header = next(reader)
    years = header[4:]
    if (header[:4] != ['Country Name', 'Country Code', 'Indicator Name', 'Indicator Code']
            or not years or not all(y.isascii() and y.isdigit() and len(y) == 4 for y in years)
            or years != sorted(set(years))):
        raise ValueError('原表欄位或年份異常')
    cards = {}
    positions = {}
    for key, base in baseline['cards'].items():
        ys = base['years']
        positions[key] = [(header.index(y), y) for y in ys]
        cards[key] = dict.fromkeys(FIELDS, 0)
    seen = set()
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f'原表第 {reader.line_num} 行欄數不符')
        key, economy = 'WB-' + row[3], row[1]
        if key not in pending:
            continue
        if not economy or (key, economy) in seen:
            raise ValueError('原表經濟體代碼空白或重複 ' + key)
        seen.add((key, economy))
        old = pending[key].pop(economy, None)
        if old is None:
            continue
        card = cards[key]
        if row[2].split() != wb.LABELS[key]['en'].split():
            card['name_candidate'] = row[2]
        for (i, year), a in zip(positions[key], old, strict=True):
            raw = row[i]
            b = number(raw) if raw else None
            kind = wb.classify(a, b)
            card[kind] += 1
            if kind not in ('exact', 'blank'):
                card.setdefault('diff', []).append(
                    [kind, economy, year, str(a) if a is not None else None, raw or None])
        # Some values after the local end year already exist in the audited ZIP.
        for i in range(positions[key][-1][0] + 1, len(header)):
            if row[i]:
                number(row[i])
                card.setdefault('later', []).append([economy, header[i], row[i]])
    if not seen:
        raise ValueError('原表沒有任何已審指標')
    for key, rest in pending.items():
        if rest:
            cards[key].update(absent=len(rest)*len(positions[key]), absent_economies=sorted(rest))
    return cards


def number(raw):
    value = Decimal(raw)
    if not value.is_finite():
        raise ValueError('原表含非有限數值')
    return value


def compare(archive, baseline, pending, report):
    if archive.stat().st_size > MAX_BYTES:
        raise ValueError('原檔超過大小上限')
    report.update(archive_sha256=wb.sha(archive), archive_bytes=archive.stat().st_size)
    with ZipFile(archive) as z:
        if z.namelist().count(MEMBER) != 1 or z.getinfo(MEMBER).file_size > MAX_BYTES:
            raise ValueError('原表缺漏、重複或超過大小上限')
        report['member_date'] = datetime(*z.getinfo(MEMBER).date_time).date().isoformat()
        with z.open(MEMBER) as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''), strict=True)
            cards = read_rows(reader, baseline, pending)
    totals = {k: sum(c[k] for c in cards.values()) for k in FIELDS}
    review = [key for key, c in cards.items()
              if c['absent'] or 'name_candidate' in c or 'diff' in c]
    later = [c['later'] for c in cards.values() if 'later' in c]
    changed = report['archive_sha256'] != baseline['archive_sha256']
    status = 'review' if review else 'archive_review' if changed else 'match'
    report.update(status=status, archive_changed=changed, totals=totals, indicators=len(cards),
                  review_ids=review, later_indicators=len(later), later_cells=sum(map(len, later)),
                  cards=cards)


def run(directory, archive=None):
    directory.mkdir(parents=True, exist_ok=False)
    report = dict(status='error', source=wb.SOURCE, member=MEMBER, baseline=wb.AUDIT,
                  mode='offline' if archive else 'download', commit=os.getenv('GITHUB_SHA'),
                  run_id=os.getenv('GITHUB_RUN_ID'), relative_tolerance=str(wb.TOL),
                  started_utc=datetime.now(timezone.utc).isoformat())
    phase = 'baseline'
    try:
        baseline = json.loads(Path(wb.AUDIT).read_text(encoding='utf-8'))
        report.update(baseline_sha256=wb.sha(wb.AUDIT), baseline_date=baseline['date'],
                      baseline_archive_sha256=baseline['archive_sha256'])
        pending = snapshots(baseline)
        with tempfile.TemporaryDirectory() as temp:
            if archive is None:
                phase = 'download'
                archive = Path(temp) / 'WDI_CSV.zip'
                report['http'] = download(archive)
            phase = 'compare'
            compare(archive, baseline, pending, report)
    except Exception as exc:
        report.update(status='error', phase=phase, error=describe(exc))
        if isinstance(exc, ValueError):
            report['detail'] = str(exc)[:200]
        summary = f'WDI 核對未完成（{phase}，{report["error"]}），請檢查報告並重試。'
        code = 2
    else:
        code = int(report['status'] != 'match')
        label = {'match': '已審範圍一致', 'review': '站內摘錄有差異，待複核',
                 'archive_review': '原檔雜湊有異，已審範圍一致，請檢查版本'}[report['status']]
        t = report['totals']
        summary = (f'WDI {report["indicators"]:,} 項。{label}。'
                   f'數值相符 {t["exact"]:,} 格，空白相符 {t["blank"]:,} 格，'
                   f'差異涉及 {len(report["review_ids"]):,} 項。'
                   f'另有 {report["later_cells"]:,} 格晚於本站摘錄末年，供評估延伸。')
        if report['review_ids']:
            summary += (f'\n\n數值變更 {t["changed"]:,} 格，精度差異 {t["precision"]:,} 格，'
                        f'補值 {t["added"]:,} 格，轉空白 {t["missing"]:,} 格，'
                        f'缺列影響 {t["absent"]:,} 格。詳見 report.json 的 review_ids 及 cards。')
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    (directory / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                           encoding='utf-8')
    (directory / 'summary.md').write_text(summary + '\n', encoding='utf-8')
    print(summary)
    return code


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, help='使用已下載的 WDI_CSV.zip 離線重查')
    parser.add_argument('--out', type=Path, help='新的報告目錄，限尚未存在的路徑')
    args = parser.parse_args()
    target = args.out or Path('reports/wdi49') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    print(target)
    raise SystemExit(run(target, args.archive))
