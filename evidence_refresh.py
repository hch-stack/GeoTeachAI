"""Re-read source products without modifying the reviewed snapshots.
Run python evidence_refresh.py > candidate.json and inspect the diff.
"""
from pathlib import Path
import json,datetime as dt,math,statistics as st,collections
from urllib.request import urlopen
from urllib.parse import urlsplit,parse_qs

def gfz_url(year):
    return f'https://geofon.gfz.de/fdsnws/event/1/query?format=text&starttime={year}-01-01&endtime={year+1}-01-01&minmagnitude=5.5'

def fetch(url):
    if urlsplit(url).hostname not in ('power.larc.nasa.gov','archive-api.open-meteo.com','geofon.gfz.de'):
        raise ValueError(url)
    with urlopen(url,timeout=90) as f:return f.read().decode()

def daily(links,read):
    a,b=[json.loads(read(u)) for u in links]
    args,q=[parse_qs(urlsplit(u).query) for u in links]
    x,y=[float(args[key][0]) for key in ['longitude','latitude']]
    if (x,y)!=(float(q['longitude'][0]),float(q['latitude'][0])) or a['geometry']['coordinates'][:2]!=[x,y]:
        raise ValueError('查詢座標不同')
    if max(abs(b['latitude']-y),abs((b['longitude']-x+180)%360-180))>.26:
        raise ValueError('回傳格點偏離過大')
    if (q.get('models')!=['era5'] or a['header']['time_standard']!='UTC' or b['utc_offset_seconds']!=0
        or a['parameters']['T2M']['units']!='C' or b['daily_units']['temperature_2m_mean']!='°C'):
        raise ValueError('產品、單位或時間基準不同')
    left=a['properties']['parameter']['T2M']
    right=b['daily']['temperature_2m_mean']
    dates=[(dt.date(2023,1,1)+dt.timedelta(days=i)).isoformat() for i in range(365)]
    if b['daily']['time']!=dates or len(right)!=365 or set(left)!={d.replace('-','') for d in dates}:
        raise ValueError('日期缺漏或重複')
    diffs=[]
    for d,v in zip(dates,right):
        u=left[d.replace('-','')]
        if v is None or u is None or u==a['header']['fill_value']:continue
        if not (-100<u<70 and -100<v<70):raise ValueError('異常氣溫')
        diffs.append(u-v)
    if not diffs:raise ValueError('無共同日期')
    return dict(matched=len(diffs),missing=365-len(diffs),mean_power_minus_era5_C=round(st.mean(diffs),3),
                mean_absolute_difference_C=round(st.mean(map(abs,diffs)),3),
                max_absolute_difference_C=round(max(map(abs,diffs)),3),request=[x,y],era5=[b['longitude'],b['latitude']])

def km(a,b,x,y):
    h=math.sin(math.radians(y-b)/2)**2+math.cos(math.radians(y))*math.cos(math.radians(b))*math.sin(math.radians(x-a)/2)**2
    return 12742.0176*math.asin(min(1,math.sqrt(h)))

def match(events,other):
    candidates={}
    seen=collections.Counter()
    for e in events:
        p=e['properties']
        x,y=e['geometry']['coordinates']
        t=dt.datetime.fromisoformat(p['utc']).timestamp()
        values=[]
        for uid,(time,lon,lat) in other.items():
            if abs(time-t)<=90 and km(x,y,lon,lat)<=100:
                values.append(uid)
                seen[uid]+=1
        candidates[p['id']]=values
    return {k:('unmatched' if not v else 'unique' if len(v)==1 and seen[v[0]]==1 else 'ambiguous') for k,v in candidates.items()}

def audit(read):
    cards=json.loads(Path('api/cards.json').read_text())
    daily_data={k:daily(v['links'],read) for k,v in cards.items() if k.startswith('ZM')}
    events=json.loads(Path('spatial/quakes.geojson').read_text())['features']
    other={}
    links=[]
    for y in range(2020,2025):
        links.append(gfz_url(y))
        text=read(links[-1])
        if not text.startswith('#EventID|Time|Latitude|Longitude'):raise ValueError('缺少 GFZ 欄名')
        dates=[]
        for line in text.splitlines()[1:]:
            cells=line.split('|')
            uid,d,lat,lon=cells[:4]
            if d[:4]!=str(y):continue
            t=dt.datetime.fromisoformat(d.rstrip('Z')).replace(tzinfo=dt.timezone.utc).timestamp()
            if uid in other or float(cells[10])<5.5:raise ValueError('GFZ 重複或規模篩選不一致')
            other[uid]=(t,float(lon),float(lat))
            dates.append(d[:7])
        if len(set(dates))!=12:raise ValueError('查詢未含完整十二月，先檢查截斷')
    result=match(events,other)
    return dict(temperature=daily_data,quakes=dict(links=links,count=len(events),comparison_count=len(other),
        method='USGS 2020–2024 M≥6 與 GFZ M≥5.5，UTC 正負 90 秒及球面 100 公里內雙向唯一才列配對候選。窗口跨年但受查詢起迄限制。不能確認規模一致或獨立觀測。',counts=dict(collections.Counter(result.values())),events=result))

if __name__=='__main__':print(json.dumps(audit(fetch),ensure_ascii=False,indent=2))
