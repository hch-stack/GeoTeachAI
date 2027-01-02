"""Concise metadata derived at build time. No runtime, ranking or prescribed workflow."""
from collections import Counter
import csv
from pathlib import Path
import re
from urllib.parse import urlsplit
from teaching_guide import SITE, load

ROW_KEYS=load('row_keys.json')
METRICS=load('metric_definitions.json')
NULL={'','null','nan','n/a'}

def keys(g,h,rows):
    # Semantic contracts use registered families and field sets. Unknown remains null.
    if not h:
        return None,None,[]
    if g in ('ages','annual','taiwan'):
        basis=('年底存量' if 'population' in h else '全年登記流量' if g=='annual' else '月登記流量')
        return '鄉鎮市區',basis,['code','period']
    if '行政區代碼' in h:
        codes={len(r['行政區代碼']) for r in rows}
        return {frozenset([8]):'鄉鎮市區',frozenset([5]):'縣市'}.get(frozenset(codes)),None,['行政區代碼']
    if g in ('climate','baseline','weather','weatherplus'):
        return '測站','多年月統計',['station','period','month']
    if g=='nature':
        return '樣線取樣點','高程模型版本',['沿線距離（公里）']
    if g in ('profiles','regions'):
        return ('經濟體' if g=='profiles' else '世界銀行區域'),'逐年',['代碼','年份']
    if g=='world':
        return '經濟體','指標年份欄',['economy']
    if {'年底人口','面積平方公里','人口密度','行政區'}<=set(h):
        return '行政區（依名稱）','年底存量',['行政區']
    if {'鄉鎮市區','年底','戶籍總人口'}<=set(h):
        return '鄉鎮市區（依名稱）','年底存量',['鄉鎮市區','年底']
    if {'查詢經度','查詢緯度','月'}<=set(h):
        return '查詢樣點','月別',['查詢經度','查詢緯度','月']
    if {'距起點公里','高程公尺','經度','緯度'}<=set(h):
        return '樣線取樣點','高程模型版本',['距起點公里']
    if {'地名','原名','索引'}<=set(h):
        return '圖資地物','圖資版本',['索引']
    if {'經度','緯度','圖載高程公尺'}<=set(h):
        return '圖載點位','圖資版本',['經度','緯度']
    if {'地區','代碼','年份','數值'}<=set(h):
        return '地區','年度欄',['代碼','年份']
    if {'經濟體','代碼','年份'}<=set(h):
        return '經濟體','年度欄',['代碼','年份']
    return None,None,[]


def is_rights(url):
    return bool(re.search(r'/(?:licen[cs]es?|(?:summary-)?terms(?:-and-conditions|-of-use)?|legal|gvp_termsofuse|copyright(?:s-and-credits)?)(?:/|$|\.)',
                          urlsplit(url).path,re.I))


def upstream(urls):
    # Partial positive matches only. Distinct IDs never prove independence.
    result=set()
    for url in urls:
        p=urlsplit(url)
        if p.hostname=='data.gov.tw':
            m=re.fullmatch(r'/(?:api/v2/rest/)?dataset/(\d+)/?',p.path)
            if m:result.add('tw:'+m[1])
        if p.hostname in ('api.worldbank.org','data.worldbank.org','www.worldbank.org'):
            m=re.search(r'/indicator/([A-Za-z0-9_.;]+)/?',p.path)
            if m:result.update('wdi:'+s for s in m[1].split(';') if s)
    return sorted(result)


def restrictions(k,limit):
    extra=''
    if k in ('C45','C46'):extra='「其他」涵蓋地區可能不同，按名稱合併有誤判風險。'
    if k=='C54':extra='戶數及面積依單位分列，0 公頃不能推論無登記戶。'
    if k in ('C21','C47'):extra='兩份水庫表收錄不同，未列不代表零。'
    if k=='C47':extra+='此 CSV 未列所在地。'
    if k in ('C76','C77','T04','T3803'):extra='跨表可能有相同計數，不能重複加總或視為獨立查證。'
    return (limit or '')+extra if extra else limit


def facts(g,c,kind):
    k=c['id']
    f={'rows':None,'upstream':upstream(c['sources'])}
    term_urls=re.findall(r'https?://[^\s，。；、）]+',c.get('terms') or '')
    legal=list(dict.fromkeys(url for url in [*c['sources'],*term_urls] if is_rights(url)))
    if legal:f['rights_links']=legal
    if not c['csv']:return f
    assert c['csv'].startswith(SITE)
    missing=Counter()
    with open(Path(c['csv'][len(SITE):]),encoding='utf-8-sig',newline='') as file:
        data=csv.DictReader(file)
        h=data.fieldnames
        if not h or len(set(h))!=len(h):raise ValueError(k)
        rows=list(data)
    for row in rows:
        if None in row or None in row.values():raise ValueError((k,'row'))
        missing.update(col for col,val in row.items() if val.strip().lower() in NULL)
    grain,basis,key=keys(g,h,rows)
    if k in ROW_KEYS:grain,basis,*key=ROW_KEYS[k]
    if not basis and '行政區代碼' in h and '全年作' in (c['period'] or ''):basis='全年作'
    if kind=='rain':basis='長期平均（年份欄非單年實測）'
    unique=None
    if key:
        unique=len({tuple(r[x] for x in key) for r in rows})==len(rows) and not any(missing[x] for x in key)
    f.update(rows=len(rows),grain=grain,basis=basis,key=key,key_unique=unique,missing=dict(missing))
    if g in METRICS:
        f['metrics']={a:b for a,b in METRICS[g].items() if a in h}
    if grain=='測站':f['station_ids']=sorted({r['station'] for r in rows})
    return f


def registration_months(year):
    """Month coverage of audited birth/death registrations, never migration."""
    inputs=load(f'guide/registrations-{year}.json')['inputs']
    by_url={}
    for month in range(1,13):
        row=inputs[f'{int(year)-1911}{month:02}']
        assert row['card']==f'TWVS{year}{month:02}'
        by_url.setdefault(row['source'],[]).append(month)
    return by_url
