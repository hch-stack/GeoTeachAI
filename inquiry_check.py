"""Read-only second-source checks. Run python inquiry_check.py --online for fresh queries."""
from collections import Counter
from pathlib import Path
import csv,json,math,re,sys
from urllib.request import urlopen

ROOT=Path(__file__).parent/'inquiry'

def table(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig') as fp:
        return list(csv.reader(fp))[1:]

def inspect(fetch=None):
    topics=json.loads((ROOT/'index.json').read_text())
    towns=Counter()
    for y,c,n,_,v in table('town'):
        towns[y,c,n[:3]]+=int(v)
    diff=[]
    for y,c,n,_,v,delta in table('county'):
        value=towns.pop((y,c,n))
        if int(v)-value!=int(delta):raise ValueError('差額與紀錄不符')
        if value!=int(v):diff.append([y,c,n,int(v),value])
    if towns:raise ValueError('未配對鄉鎮')
    results={'同源核對_縣市與鄉鎮差異_公斤':diff}
    capitals=table('capital')
    sources=topics[7]['sources']
    if fetch:
        raw=json.loads(fetch(sources[1]))['elevation']
        if len(raw)!=len(capitals) or len(sources)!=len(raw)+3:raise ValueError('點位數不符')
    points=[]
    for i,(iso,city,x,y,a,b) in enumerate(capitals):
        if fetch:
            text=fetch(sources[i+3]).decode()
            a=float(re.search(r'^\[0\], (.+)',text,re.M)[1])
            for label,target in [('lat',y),('lon',x)]:
                val=float(text.split('z.'+label+'[1]')[1].splitlines()[1])
                if abs(val-float(target))>1/120+1e-7:raise ValueError('格點未對齊')
            b=raw[i]
        a,b=float(a),float(b)
        if not all(math.isfinite(t) and -500<t<9000 for t in [a,b]):raise ValueError('高程不合理')
        points.append(dict(city=city,ETOPO=a,GLO90=b,difference_m=round(a-b,2),
                           review=(a>2000)!=(b>2000),above_2000=(a>2000 and b>2000)))
    results['雙產品_門檻判定不同須複核_非獨立測量']=points
    if fetch:
        for t in topics[14:]:
            url=t['sources'][0]
            key=url.split('/indicator/')[1].split('?')[0]
            m,data=json.loads(fetch(url))
            if not (m['pages']==1 and m['total']==len(data) and all(r['indicator']['id']==key and 2000<=int(r['date'])<=2024 for r in data)):
                raise ValueError(key)
            results[key]={'version':m['lastupdated'],'non_null_including_aggregates':sum(r['value'] is not None for r in data)}
    return results

def net(url):
    if not url.startswith(('https://www.ngdc.noaa.gov/','https://api.open-meteo.com/','https://api.worldbank.org/')):
        raise ValueError(url)
    with urlopen(url,timeout=35) as stream:return stream.read(4000000)

if __name__=='__main__':
    print(json.dumps(inspect(net if '--online' in sys.argv else None),ensure_ascii=False,indent=2,allow_nan=False))
