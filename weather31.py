"""Build two separate rainfall archives from data.gov.tw downloads 48901 JSON and 160487 CSV.
Run python weather31.py DIRECTORY where input filenames are the dataset numbers. No API keys.
"""
from pathlib import Path
from collections import defaultdict
import sys, calendar, csv, hashlib, json, datetime

root=Path(__file__).resolve().parent/'spatial'
def write(name,data):
    (root/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
def header(p,credit):
    return dict(source='https://data.gov.tw/dataset/'+p.name,provider=credit,license='政府資料開放授權條款第1版',license_url='https://data.gov.tw/license',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),unit='mm',fields='各月 daily_mm 從 1 日依序排列。缺測為 null，整月缺列不補。僅數值完整才計 total_mm 和 rain_days_ge1（≥1 毫米）。')
def parsed(x):
    if x in ('','--','X','T',None):return None
    a=float(x)
    assert 0<=a<3000
    return a
def month(ym,values):
    n=calendar.monthrange(int(ym[:4]),int(ym[5:]))[1]
    assert len(values)==n
    vals=[parsed(x) for x in values]
    count=n-vals.count(None)
    return dict(month=ym,days=count,daily_mm=vals,total_mm=round(sum(vals),2) if count==n else None,rain_days_ge1=sum(x>=1 for x in vals) if count==n else None)
def cwa(p):
    data=json.loads(p.read_bytes())['cwaopendata']
    auto={r['id']:r for r in json.loads((root/'auto.json').read_bytes())}
    out=header(p,'中央氣象署')
    out.update(sent=data['sent'],scope='C0 自動站，依季檔座標。舊逐時快照僅比站碼與座標，不能推定同址。單季不能推論長期。X 故障、T 雨跡和無觀測均不作精確數值。')
    sites=[]
    for r in data['resources']['resource']['data']['surfaceObs']['location']:
        s=r['station'];id=s['StationID']
        if not id.startswith('C0'):continue
        x,y=float(s['StationLongitude']),float(s['StationLatitude'])
        assert 115<x<125 and 18<y<28
        match='站碼未配對' if id not in auto else ('座標差超過 0.001 度' if max(abs(x-auto[id]['x']),abs(y-auto[id]['y']))>.001 else '座標差在 0.001 度內')
        raw=defaultdict(list)
        for t in r['stationObsTimes']['stationObsTime']:
            date=datetime.date.fromisoformat(t['Date']);ym=t['Date'][:7]
            assert date.day==len(raw[ym])+1
            raw[ym].append(t['weatherElements']['Precipitation'])
        sites.append(dict(id=id,name=s['StationName'],lon=x,lat=y,auto_snapshot=match,months=[month(ym,v) for ym,v in sorted(raw.items())]))
    assert len({s['id'] for s in sites})==len(sites)
    out['sites']=sites
    return out
def taipei(p):
    out=header(p,'臺北市政府工務局水利工程處')
    out.update(scope='僅取 2018 至 2025 年日雨量，站名依市府欄位。非氣象署站碼。未確認歷史站址、遷站或設備自動化，請勿據站名拼接其他網路或推論趨勢。原檔日值 0 照錄，無法排除原始缺測被填零。')
    stations=defaultdict(dict)
    with p.open(encoding='utf-8-sig') as f:
        rows=csv.reader(f)
        assert next(rows)[2:33]==[str(i)+'日雨量' for i in range(1,32)]
        for name,ym,*values in rows:
            if len(ym)!=6 or not '201801'<=ym<='202512':continue
            key=ym[:4]+'-'+ym[4:]
            n=calendar.monthrange(int(ym[:4]),int(ym[4:]))[1]
            assert key not in stations[name] and len(values)>=31 and all(x in ('0','') for x in values[n:31])
            stations[name][key]=month(key,values[:n])
    sites=[]
    for name,months in sorted(stations.items()):
        annual={}
        for y in range(2018,2026):
            v=[months.get(f'{y}-{m:02d}',{}).get('total_mm') for m in range(1,13)]
            annual[str(y)]=None if None in v else round(sum(v),2)
        sites.append(dict(name=name,annual_mm=annual,months=[months[m] for m in sorted(months)]))
    out['sites']=sites
    return out
if __name__=='__main__':
    d=Path(sys.argv[1])
    for fn,a in [('weather31.json',cwa(d/'48901')),('weather31-taipei.json',taipei(d/'160487'))]:
        write(fn,a)
        print(fn,len(a['sites']),sum(len(s['months']) for s in a['sites']))
