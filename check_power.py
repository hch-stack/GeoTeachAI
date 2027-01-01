"""Audit POWER climatologies from pinned public station queries. stdout is for review."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

MONTHS='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
PERIOD='2001–2025 年格網氣候統計'


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def checked(condition, reason):
    if not condition:
        raise ValueError(reason)


def fetch(url):
    path=urlsplit(url)
    checked(path.scheme=='https' and path.netloc=='power.larc.nasa.gov' and
            path.path=='/api/temporal/climatology/point', '氣候來源有異動')
    sleep(.6)
    with urlopen(url,timeout=25) as response:
        checked(response.status==200 and urlsplit(response.url).netloc==path.netloc, '氣候原表網址變更')
        return response.read(256000)


def verify(raw,url,rows):
    point=json.loads(raw)
    coord=point['geometry']['coordinates'][:2]
    query=parse_qs(urlsplit(url).query)
    checked(coord==[float(query[k][0]) for k in ('longitude','latitude')], '原表座標有誤')
    header=point['header']
    checked(header['range'].endswith('(January 2001 - December 2025)') and header['time_standard']=='LST','常年統計期間或時制改變')
    checked(len(rows)==12 and len({r[0] for r in rows})==1, '月份不齊或地名不一致')
    for i,row in enumerate(rows):
        checked(coord==list(map(float,row[1:3])) and int(row[3])==i+1, '站內座標或月份不同')
        for j,(k,u) in enumerate([('T2M','C'),('PRECTOTCORR','mm/day')]):
            value=point['properties']['parameter'][k][MONTHS[i]]
            checked(point['parameters'][k]['units']==u and value!=header['fill_value'] and
                    float(row[4+j])==value, f'{row[0]} {i+1} 月 {k} 有異動')
    return dict(url=url,sha256=sha256(raw).hexdigest(),coordinates=coord,checks=24)


def audit():
    cards=json.loads(Path('api/cards.json').read_text())
    result={'date':datetime.now(timezone.utc).date().isoformat(),'period':PERIOD,'records':{},'pending':{}}
    cache={}
    for key,card in cards.items():
        if not re.fullmatch('CL[0-9]{2}',key):
            continue
        try:
            checked(card['period']==PERIOD and len(set(card['links']))==2,'期間或來源數量異動')
            paths=[f'api/{key}.json',f'samples/{key}.csv']
            rows=json.loads(Path(paths[0]).read_bytes())
            with open(paths[1],encoding='utf-8-sig') as f:
                checked([r[:6] for r in list(csv.reader(f))[1:]]==rows and len(rows)==24,'站內 CSV 與 API 異動')
            reports=[]
            for i,url in enumerate(card['links']):
                if url not in cache:
                    cache[url]=fetch(url)
                reports.append(verify(cache[url],url,rows[12*i:12*i+12]))
            result['records'][key]=dict(inputs=reports,hashes=[digest(p) for p in paths])
        except Exception as e:
            result['pending'][key]=str(e)[:130]
    return result


def reviewed(report,cards):
    if report['period']!=PERIOD:
        return
    for key,p in report['records'].items():
        if key not in cards or key in report['pending'] or cards[key]['period']!=PERIOD:
            continue
        if len(p['inputs'])!=2 or cards[key]['links']!=[i['url'] for i in p['inputs']]:
            continue
        if not all(i['checks']==24 and re.fullmatch('[a-f0-9]{64}',i['sha256']) for i in p['inputs']):
            continue
        if p['hashes']==[digest(f'api/{key}.json'),digest(f'samples/{key}.csv')]:
            yield key


if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
