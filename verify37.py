"""Optional live audit. Read-only and deliberately separate from the offline build."""
import csv
import hashlib
import json
import re
import statistics
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

def download(url):
    with urlopen(url,timeout=35) as response:
        data=response.read()
    print(url,len(data),hashlib.sha256(data).hexdigest())
    return data

def pair(noaa,scripps):
    a,b={},{}
    for line in noaa.splitlines():
        r=line.split()
        if not r or not r[0].isdigit() or not 1991<=int(r[0])<=2025:continue
        key=f'{int(r[0])}-{int(r[1]):02}'
        if key in a:raise ValueError('NOAA 重複月份')
        if int(r[5])>0 and min(map(float,[r[3],r[6],r[7]]))>=0:
            a[key]=Decimal(r[3])
    for r in csv.reader(scripps.splitlines(),skipinitialspace=True):
        if len(r)!=11 or not r[0].strip().isdigit() or not 1991<=int(r[0])<=2025:continue
        key=f'{int(r[0])}-{int(r[1]):02}'
        if key in b:raise ValueError('Scripps 重複月份')
        if r[-1].strip()=='MLO' and min(float(r[4]),float(r[5]))>0:
            b[key]=Decimal(r[4])
    return {k:(a[k],b[k],a[k]-b[k]) for k in sorted(a.keys()&b.keys()) if not '2022-11'<=k<='2023-07'}

def audit_co2():
    d=json.loads(Path('review/independent.json').read_text(),parse_float=Decimal)
    files=[download(d[k]['url']) for k in ('primary','secondary')]
    rows=pair(*(v.decode('utf-8-sig') for v in files))
    reference={k:(a,b,delta) for k,a,b,delta,*_ in d['sample']}
    if rows!=reference:raise ValueError('月值或合格月份改變，請人工查核')
    print('MLO 配對',len(rows),'月，平均絕對差 ppm',round(statistics.mean(abs(x[2]) for x in rows.values()),3))
    for k,body in zip(('primary','secondary'),files):
        if hashlib.sha256(body).hexdigest()!=d[k]['sha256']:raise ValueError('原表版本變動，請複核期間及校正方法')

def audit_world():
    table={}
    version=set()
    for url in Path('investigate/density.txt').read_text().splitlines():
        if not url.startswith('https://api.worldbank.org/'):continue
        meta,data=json.loads(download(url))
        code=url.split('/indicator/')[1].split('?')[0]
        version.add(meta['lastupdated'])
        if meta['pages']!=1 or len(data)!=meta['total']:raise ValueError('WDI 分頁不全')
        series={}
        for r in data:
            iso=r['countryiso3code']
            if iso not in ('JPN','BRA'):continue
            if iso in series or r['date']!='2022' or r['indicator']['id']!=code or not r['value']:
                raise ValueError('WDI 口徑或缺值')
            series[iso]=r['value']
        table[code]=series
    if len(version)!=1:raise ValueError('資料版本不一致')
    for iso in ('JPN','BRA'):
        pop=table['SP.POP.TOTL'][iso]
        area=table['AG.LND.TOTL.K2'][iso]
        density=table['EN.POP.DNST'][iso]
        print(iso,version,pop,area,pop/area,density,'同源試算')
        if abs(pop/area-density)>1e-6:raise ValueError('密度有差異，請查原表')

def audit_tw():
    url=next(l for l in Path('investigate/stations.txt').read_text().splitlines() if l.endswith('/Taiwan_precp.html'))
    html=download(url).decode()
    rain={name:[float(v) for v in re.findall(r'<td[^>]*>([0-9.]+)</td>',row)]
          for name,row in re.findall(r'<th[^>]*>([^<]+)</th>(.*?)</tr>',html,re.S)}
    stations=json.loads(Path('spatial/stations.json').read_text())
    for a in stations:
        if rain.get(a['name'])!=a['降水量_毫米']:raise ValueError('站名或雨量改變 '+a['name'])
    print('氣象署雨量',len(stations),'站，各 13 值與存檔相符')
    url=next(l.split()[-1] for l in Path('cards/Q04.txt').read_text().splitlines() if 'opendata.wra.gov.tw' in l)
    rows=json.loads(download(url))
    ref=json.loads(Path('api/Q04.json').read_text())
    for name,length,area in ref:
        found=[(Decimal(r['basinlength']),Decimal(r['drainageareaha'])) for r in rows if r['rivername']==name]
        if found!=[(Decimal(length),Decimal(area))]:raise ValueError('主流長度或流域面積有變 '+name)
    print('水利署',len(ref),'條主流長度及面積相符')

if __name__=='__main__':
    failed=[]
    for fn in [audit_co2,audit_world,audit_tw]:
        try:fn()
        except Exception as ex:
            failed.append(fn.__name__)
            print(fn.__name__,str(ex))
    if failed:raise SystemExit('未通過 '+','.join(failed))
