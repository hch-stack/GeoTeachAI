"""Run from repository root. No writes to the published data."""
import argparse, csv, json, math, os, time
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit, quote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from crosscheck import contrast,load
from monitor_taiwan import RECENT, check_taiwan
from monitor_retry import retry_read, describe

def read(name):
    return json.loads(Path('api/'+name+'.json').read_text(encoding='utf-8'))

def sources():
    urls=defaultdict(set)
    for k,d in read('cards').items():
        for u in d['links']:
            urls[u].add(k)
    for item in read('wmts'):
        for key in ('capabilities','official'):
            urls[item[key]].add(item['id'])
    for level in ['adm0','adm1']:
        urls[read('regions')[level]['source']].add(level)
    urls[read('curriculum')['source']].add('課綱')
    urls['https://forms.gle/mjpzQpvxg2ZSvfqYA'].add('表單')
    return urls

def classify(status):
    if status in (404,410):return '疑似失效'
    if status in (401,403,429):return '權限或限流'
    if 200<=status<300:return '可連線'
    return '待重測'

def probe(url):
    if not url.startswith('https://'):return '略過非 HTTPS',''
    url=quote(url.split('#',1)[0],safe=":/?[]@!$&'()*+,;=%")
    for method in ['HEAD','GET']:
        try:
            req=Request(url,method=method,headers={'User-Agent':'GeoTeachAI-LinkCheck/1.0 (+https://github.com/hch-stack/GeoTeachAI)'})
            with urlopen(req,timeout=10) as r:
                return classify(r.status),str(r.status)
        except HTTPError as e:
            if method=='HEAD' and e.code in (400,403,404,405,406,410,501,502,503,504):continue
            return classify(e.code),str(e.code)
        except Exception as e:
            if method=='HEAD':continue
            return '待重測',type(getattr(e,'reason',e)).__name__

def check_links(urls):
    groups=defaultdict(list)
    for u in sorted(urls):groups[urlsplit(u).hostname].append(u)
    # Keep a single request in flight per host, including fallback requests.
    def group(items):
        report=[]
        limited=False
        for u in items:
            state,info=('權限或限流','429 後暫停同站') if limited else probe(u)
            limited=limited or info=='429'
            report.append([state,','.join(sorted(urls[u])),u,'','','',info])
            if not limited:time.sleep(0.6)
        return report
    with ThreadPoolExecutor(8) as pool:
        return [r for batch in pool.map(group,groups.values()) for r in batch]

def compare(obs,expected,url):
    out=[]
    for k,code,year,old in expected:
        v=obs.get((code,year))
        if v is None or not math.isclose(v,float(old),rel_tol=1e-10,abs_tol=1e-11):
            out.append(['缺值' if v is None else '數值改變',k,url,code,year,old,v])
    return out

def check_data():
    lookup=defaultdict(list)
    versions=defaultdict(set)
    for k,d in read('verified').items():
        with open('samples/'+k+'.csv',encoding='utf-8-sig') as f:
            header,*rows=csv.reader(f)
        if len(rows)*len(d['original'])!=d['checks']:raise ValueError(k)
        for j,u in enumerate(d['original']):
            versions[u].add(d['version'])
            lookup[u].extend((k,r[1],r[2],r[j+3]) for r in rows)
    get_series=retry_read(load)
    def series(u):
        try:
            m,data=get_series(u)
            if m['pages']!=1 or m['sourceid']!='2' or not data or any('/indicator/'+r['indicator']['id']+'?' not in u for r in data):
                raise ValueError()
            obs={(r['countryiso3code'],r['date']):r['value'] for r in data}
            diff=compare(obs,lookup[u],u)
            ids=','.join(sorted({r[0] for r in lookup[u]}))
            state='版本更新' if versions[u]!={m['lastupdated']} else '版本一致'
            return [[state,ids,u,'','',','.join(sorted(versions[u])),m['lastupdated']],*diff]
        except Exception as e:
            return [['資料讀取失敗',','.join(sorted({r[0] for r in lookup[u]})),u,'','','',describe(e)]]
    with ThreadPoolExecutor(3) as pool:
        out=[r for batch in pool.map(series,sorted(lookup)) for r in batch]
    old=read('comparison')
    try:
        new=retry_read(contrast)()
        for key in ('IBGE','WDI','version'):
            state=('版本更新' if key=='version' else '數值改變') if new[key]!=old[key] else '一致'
            out.append([state,'R3901',old['links'][int(key!='IBGE')],'BRA',key,old[key],new[key]])
    except Exception as e:
        out.append(['資料讀取失敗','R3901',old['links'][0],'','','',type(e).__name__])
    print('WDI expected observations:',sum(map(len,lookup.values())))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scope',choices=['links','data','taiwan','all'],default='all')
    parser.add_argument('--output-dir',type=Path,default=Path('reports'))
    args=parser.parse_args()
    out=args.output_dir
    out.mkdir(parents=True,exist_ok=True)
    report=[]
    if args.scope in ('taiwan','all'):
        # Weekly, manual and local runs require live sources.
        allow_recent = os.getenv('GITHUB_EVENT_NAME') == 'push' and os.getenv('GEOTEACH_EXTENDED') != '1'
        report.extend(check_taiwan(out, allow_recent=allow_recent))
    if args.scope in ('data','all'):report.extend(check_data())
    if args.scope in ('links','all'):report.extend(check_links(sources()))
    if args.scope!='links' and (os.getenv('GITHUB_EVENT_NAME') in ('schedule','workflow_dispatch') or os.getenv('GEOTEACH_EXTENDED')=='1'):
        from audit42 import scheduled
        report.extend(scheduled(args.scope))
    counts=Counter(row[0] for row in report)
    with (out/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['判定','編號','網址','地區','年或項目','原值','現值或狀態'])
        w.writerows(report)
    pending=[r for r in report if r[0] not in ('一致','版本一致','可連線',RECENT)]
    summary='## GeoTeachAI 來源檢查\n\n'+'　'.join(f'{k} {n}' for k,n in counts.items())+'\n\n'
    for row in report:
        if row[0] == RECENT:
            summary+=f'**{row[1]} {RECENT}**　{row[6]}。週檢與手動巡檢仍須直連。\n\n'
    summary+='版本更新不一定改動既有數值。連線失敗請回原站複核。明細見 results.csv。\n\n'
    if args.scope in ('taiwan','all'):
        summary+='臺灣原表的檢查時間、來源、SHA-256 和比對筆數見 taiwan.json。\n\n'
    summary+='\n'.join(f'- {r[0]} · {r[1][:60]} · {r[3]} {r[4]} · {r[5]} → {r[6]}' for r in pending[:25])
    print(summary)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write(summary+'\n')
    raise SystemExit(int(bool(pending)))
