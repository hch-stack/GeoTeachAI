"""Audit only the economy × year cells present in the repository's WDI snapshots.

Run from repository root: python check_wdi48.py <official WDI_CSV.zip>.
Keep the World Bank archive outside the repository. No downloads during build.
"""
import csv
import hashlib
import io
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile
from wdi47 import LABELS

SOURCE='https://databank.worldbank.org/data/download/WDI_CSV.zip'
AUDIT='guide/wdi48.json'
TOL=Decimal('1e-10')

def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def paths(key):
    return [Path('library/data/world',key+'.'+ext) for ext in ('csv','json')]

def local(key):
    table,packet=paths(key)
    with table.open(encoding='utf-8-sig',newline='') as f:
        header,*rows=csv.reader(f)
    d=json.loads(packet.read_text(),parse_float=Decimal)
    if d['id']!=key or d['code']!=key[3:] or d['fields']!=header or header[0]!='economy' or len(set(header))!=len(header):
        raise ValueError('Schema or identity mismatch '+key)
    data={r[0]:[Decimal(x) if x else None for x in r[1:]] for r in rows}
    if len(rows)!=len(data) or d['count']!=len(data) or d['rows']!=[[x or None for x in r] for r in rows] or any(len(r)!=len(header) for r in rows):
        raise ValueError('CSV/JSON mismatch '+key)
    return header[1:],data

def classify(a,b):
    if a is None:return 'blank' if b is None else 'added'
    if b is None:return 'missing'
    if a==b:return 'exact'
    if a*b>0 and abs(a-b)<=TOL*abs(b):return 'precision'
    return 'changed'

def audit(archive):
    cards={}
    by_code={}
    for key,z in LABELS.items():
        years,data=local(key)
        by_code[key[3:]]=(years,data)
        cards[key]=dict(csv_sha256=sha(paths(key)[0]),json_sha256=sha(paths(key)[1]),
            years=years,economies=len(data),name_match=True,exact=0,precision=0,blank=0,changed=0,missing=0,added=0,absent=0)
    with ZipFile(archive) as z, z.open('WDICSV.csv') as stream:
        release='-'.join('%02d'%x for x in z.getinfo('WDICSV.csv').date_time[:3])
        reader=csv.reader(io.TextIOWrapper(stream,encoding='utf-8-sig',newline=''))
        h=next(reader)
        if h[:4]!=['Country Name','Country Code','Indicator Name','Indicator Code'] or len(h)!=len(set(h)):
            raise ValueError('Unrecognized WDI header')
        pos={v:i for i,v in enumerate(h)}
        seen=set()
        for row in reader:
            economy,code=row[1],row[3]
            if code not in by_code:continue
            if (code,economy) in seen:raise ValueError('Duplicate official row')
            seen.add((code,economy))
            years,data=by_code[code]
            if economy not in data:continue
            key='WB-'+code
            result=cards[key]
            result['name_match'] &= ' '.join(row[2].split())==' '.join(LABELS[key]['en'].split())
            for year,a in zip(years,data.pop(economy),strict=True):
                raw=row[pos[year]]
                b=Decimal(raw) if raw else None
                status=classify(a,b)
                result[status]+=1
                if status in ('changed','missing','added'):
                    result.setdefault('diff',[]).append([economy,year,str(a) if a is not None else '',raw])
    for code,(ys,rest) in by_code.items():
        if rest:
            result=cards['WB-'+code]
            result.update(absent=len(rest)*len(ys),absent_economies=sorted(rest))
    return dict(source=SOURCE,archive_sha256=sha(archive),member='WDICSV.csv',member_date=release,
                date=datetime.now(timezone.utc).date().isoformat(),relative_tolerance=str(TOL),cards=cards)

if __name__=='__main__':
    result=audit(sys.argv[1])
    Path(AUDIT).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')

def passed(key,r):
    """Require all source data and both local formats to match exactly."""
    years,data=local(key)
    count=sum(v is not None for row in data.values() for v in row)
    return (r.get('name_match') is True and count>0 and r['exact']==count
            and r['blank']==len(years)*len(data)-count and r['years']==years
            and r['economies']==len(data) and not r.get('diff')
            and all(r[x]==0 for x in ('changed','missing','added','absent','precision'))
            and [r['csv_sha256'],r['json_sha256']]==[sha(p) for p in paths(key)])

def apply(coverage,evidence,site):
    audit=json.loads(Path(AUDIT).read_text())
    if (audit['source']!=SOURCE or audit['member']!='WDICSV.csv' or
        set(audit['cards'])!=set(LABELS) or len(audit['archive_sha256'])!=64):
        raise ValueError('Check WDI audit metadata')
    for key,r in audit['cards'].items():
        if coverage.get(key)=='C' and passed(key,r):
            coverage[key]='B'
            evidence[key]=dict(date=audit['date'],checks=r['exact'],blanks=r['blank'],
                scope=f"本站摘錄 {r['economies']} 個經濟體、{len(r['years'])} 個年份，{r['exact']:,} 個數值及 {r['blank']:,} 個空白與世界銀行原表相符。同源核對。",
                source=site+AUDIT,original=SOURCE,member_date=audit['member_date'])

METHODS={
 'amount':('分級符號圖','總量以符號大小表達。面積或人口基數會影響總量，不能解讀為強度。'),
 'relative':('分層設色圖','同年同口徑比較，先確認分母及單位。缺值另標，分級相同才能跨圖比較。'),
 'signed':('正負長條圖','以零為基準，保留負號。淨額與總量不能混用。'),
 'local':('單一經濟體時間圖','各地貨幣單位不同，禁止直接跨國排名。核對換幣、基期及通膨。'),
 'base':('基期指數時間圖','各地相對各自基期的變化，不表示絕對規模或價格高低。'),
 'score':('橫向點圖','同年同尺度排列。分數或比值不表示總量，保留原量尺。'),
 'rain':('長期平均分層設色圖','經濟體長期平均，年份欄不是當年實測。不得推論降水趨勢或繪成測站等雨量線。'),
 'review':('暫緩製圖','僅供查閱原值。')
}

def recommendations():
    with open('wdi-methods.tsv',encoding='utf-8') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    result={r['id']:r for r in rows}
    if len(rows)!=len(result) or set(result)-set(LABELS):
        raise ValueError('Check WDI method IDs')
    return result

def assess(d,rule,geo):
    kind=rule['method']
    chart,note=METHODS[kind]
    if rule['limit']!='—':
        note+=' '+rule['limit']
    years=d['fields'][1:]
    coverage=[]
    neg=0
    for i,year in enumerate(years,1):
        vals={r[0]:Decimal(r[i]) for r in d['rows'] if r[i] is not None}
        neg+=sum(v<0 for v in vals.values())
        mapped=[v for k,v in vals.items() if k in geo]
        coverage.append([year,len(vals),len(mapped),len(set(mapped))])
    longest=max(sum(v is not None for v in r[1:]) for r in d['rows'])
    if kind in ('base','local'):
        if longest<3:
            chart='資料表'
            note+=' 單一經濟體不足三期，僅列原值。'
        else:
            note+=' 只選至少三期有值者，橫軸依實際年份留距，缺年不補線。'
    if kind=='amount' and neg:
        raise ValueError('Negative amount needs review '+d['id'])
    if kind=='signed' and not neg:
        chart='零起點長條圖'
        note='本表未見負數。若日後出現負數，保留符號並使用零基準。'
        if rule['limit']!='—':note+=' '+rule['limit']
    if kind=='relative' and neg:
        note+=' 跨零時以零為分界，使用雙向色階。'
    return dict(chart=chart,limit=note,negative_cells=neg,longest_series=longest,
                coverage=coverage,default_url=None)
