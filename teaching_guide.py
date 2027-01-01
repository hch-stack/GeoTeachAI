"""Small shared vocabulary and evidence register. Never infer verification from a working link."""
from collections import Counter
import csv
import check_household, check_power, check_age42
from hashlib import sha256
from html import escape
import json
from pathlib import Path as P

SITE = 'https://hch-stack.github.io/GeoTeachAI/'
LEGEND = {
    'A': '兩個獨立來源已核對同一組數值',
    'B': '已對照原表，限紀錄列出的範圍',
    'C': '已檢查檔案及列數，數值待核對',
    'D': '僅有來源，請至原站查詢',
    'E': '須連線取值，尚未核對'
}


def load(path):
    return json.loads(P(path).read_bytes())


def save(path, obj):
    P(path).write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def digest(path):
    return sha256(P(path).read_bytes()).hexdigest()


def check_file(path, fingerprint, count):
    if not count or digest(path) != fingerprint:
        raise ValueError(f'檔案或筆數不符 {path}')
    with P(path).open(encoding='utf-8-sig', newline='') as f:
        if sum(1 for _ in csv.reader(f)) != count + 1:
            raise ValueError(f'列數不符 {path}')


def quality():
    coverage = {}
    evidence = {}
    for key, card in load('api/cards.json').items():
        if card['access'] == 'csv':
            table = load(f'api/tables/{key}.json')
            check_file(f'samples/{key}.csv', table['sha256'], len(table['rows']))
            coverage[key] = 'C'
        else:
            coverage[key] = {'source': 'D', 'live': 'E'}[card['access']]
    for batch in load('core/index.json')['batches']:
        for row in load(batch['url'].removeprefix(SITE)):
            check_file(row['csv'].removeprefix(SITE), row['sha256']['csv'], row['count'])
            coverage[row['id']] = 'C'
    verified = load('api/verified.json')
    audit = load('guide/wdi-check.json')
    current = (audit['differences'] == audit['versions_changed'] == 0
               and audit['values'] == sum(v['checks'] for v in verified.values())
               and audit['tables'] == len({url for v in verified.values() for url in v['original']})
               and audit['files'] == {f:digest(f) for f in ('guide/wdi-snapshots.json','api/verified.json')})
    for key, proof in load('guide/wdi-snapshots.json').items():
        record = verified.get(key)
        if (current and coverage.get(key) == 'C' and record and record['checks'] > 0
                and proof == [digest(f'samples/{key}.csv'), record['version'], record['checks']]):
            coverage[key] = 'B'
            evidence[key] = {'date': audit['checked_at'][:10], 'version': record['version'], 'checks': record['checks'],
                             'source': SITE+'api/verified.json'}
    for proof in load('guide/checks.json'):
        key = proof['id']
        if (coverage.get(key) == 'C' and proof['file'] == f'samples/{key}.csv'
                and digest(proof['file']) == proof['local_sha256'] and proof['status'] == '一致'
                and proof['differences'] == 0 and proof['expected_numbers'] > 0):
            coverage[key] = 'B'
            evidence[key] = {'date': proof['checked_at'][:10], 'scope': proof['scope'],
                             'checks': proof['expected_numbers'], 'source': SITE+'guide/checks.json'}
    for year in check_household.YEARS:
        path = f'guide/registrations-{year}.json'
        registration = load(path)
        for key, scope in check_household.reviewed(year,registration).items():
            if coverage.get(key) == 'C':
                coverage[key] = 'B'
                evidence[key] = dict(date=registration['date'], scope=scope,
                                     checks=check_household.CHECKS, source=SITE+path)
    for path,review,scope,checks in [
        ('guide/age42.json', check_age42.reviewed, '年底村里原表逐齡加總，核對四種人口數、高齡占比、扶養比。', 368*6),
        ('guide/power42.json', lambda a:check_power.reviewed(a, load('api/cards.json')), '2001–2025 年兩個格網樣點的十二個月均溫與平均每日降水。未核定換算後的月總量。', 48)]:
        proof=load(path)
        for k in review(proof):
            if coverage.get(k)=='C':
                coverage[k]='B'
                evidence[k]=dict(date=proof['date'], scope=scope, checks=checks, source=SITE+path)
    import check_wdi48
    check_wdi48.apply(coverage,evidence,SITE)
    if coverage.keys() != load('answers/cards.json').keys():
        raise ValueError('查證清單與全庫不一致')
    return dict(legend=LEGEND, wdi_audit=SITE+'guide/wdi-check.json', note='version 是原表版本日期，非查證日。沒有 date 代表未留查證日期。B 不表示獨立雙來源。',
                counts=Counter(coverage.values()), cards=coverage, evidence=evidence)


def publish():
    audit = quality()
    save('guide/quality.json', audit)
    terms = load('concepts.json')
    layers = load('spatial/layers.json')
    lessons = {}
    for item in load('api/lessons.json')['items']:
        lesson = load(item['url'].removeprefix(SITE))
        lessons[item['code']] = dict(alias=item['alias'], stage=item['stage'], topic=lesson['topic'],
                                     cards=list(dict.fromkeys(lesson['selection']['ids']+lesson['ids'])), url=item['url'])
    tables = load('tables/cards.json')
    answers = load('answers/cards.json')
    doc = ['<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>教學用語與查證範圍｜GeoTeachAI</title><link rel="stylesheet" href="../style.css"><main class="narrow">',
           '<a href="../directory.html">← 找資料</a><h1>教學用語與查證範圍</h1>',
           '<p><a href="topics.json">主題與課綱 JSON</a> · <a href="quality.json">全庫查證紀錄</a> · <a href="../place-names.json">測站地名對照</a></p>',
           '<p>請先核對年份、地區、單位與缺值。相關主題只供探索，不能當作相同指標。課綱連結依共用資料卡整理，請再看各條目的證據缺口。</p>']
    for term in terms:
        ids = term['cards']
        term['lessons'] = [code for code, entry in lessons.items() if set(ids).intersection(entry['cards'])]
        term['resources'] = {k: tables.get(k, answers[k]['url']) for k in ids}
        doc.append('<h2>'+escape('、'.join([term['term'], *term['aliases']]))+'</h2><p>'+escape(term['note']+' '+term['method'])+'</p>')
        links = [(k+'（'+audit['cards'][k]+'）', u) for k,u in term['resources'].items()]
        links.extend((layers[k]['title'], SITE+'spatial/'+layers[k]['file']) for k in term['layers'])
        links.extend(term['links'])
        doc.append('<p>'+' · '.join(f'<a href="{escape(url)}">{escape(label)}</a>' for label,url in links)+'</p>')
    doc.insert(6, '<section id="quality"><h2>查證標示</h2>'+''.join(
        f'<p>{k}　{v}（{audit["counts"][k]:,} 張）</p>' for k,v in LEGEND.items())+
        '<p>'+audit['note']+' <a href="checks.json">臺灣比對範圍</a> · <a href="../api/verified.json">世界銀行比對範圍</a> · <a href="wdi-check.json">巡檢紀錄</a></p>'+
        '<details><summary>各月及全年出生、死亡登記的原表核對紀錄</summary><p>按登記年月逐村里加總，未核對遷移欄位。'+
        ' · '.join(f'<a href="registrations-{y}.json">{y}</a>' for y in check_household.YEARS)+'</p></details></section>')
    P('guide/topics.html').write_text('\n'.join(doc)+'\n</main></html>\n')
    used = {k for t in terms for k in t['layers']}
    save('guide/topics.json', dict(instructions='同義詞可搜尋，related 僅供延伸。依 resources 讀數值、期間、來源及製圖網址。沒有數值須回原站，不得代填。課綱關聯只表示共用卡片，讀 url 查 gap。',
        quality=SITE+'guide/quality.json', terms=terms, lessons=lessons, places=SITE+'place-names.json',
        layers={k:dict(v,url=SITE+'spatial/'+v['file']) for k,v in layers.items() if k in used}))


if __name__ == '__main__':
    publish()
