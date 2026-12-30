"""Compare two independently published solutions, not independent station networks."""
import math,json
from datetime import datetime,timezone,timedelta
from urllib.request import urlopen

US='https://earthquake.usgs.gov/earthquakes/feed/v1.0/detail/us7000m9g4.geojson'
GF='https://geofon.gfz.de/fdsnws/event/1/query?starttime=2024-04-02T23:57:00&endtime=2024-04-02T23:59:00&minmag=7&format=text'

def compare(us,gf):
    d=json.loads(us)
    props=d['properties']
    records=[r.split('|') for r in gf.decode().splitlines() if r.startswith('gfz2024gnxm|')]
    if len(records)!=1 or d['id']!='us7000m9g4' or props['net']!='us' or d['geometry']['type']!='Point':
        raise ValueError('事件或發布單位不符')
    g=records[0]
    if g[7]!='GFZ' or g[9]!='Mw' or props['magType']!='mww':raise ValueError('請重查來源及規模類型')
    lon,lat,depth=d['geometry']['coordinates']
    glat,glon,gdepth=map(float,g[2:5])
    t=datetime.fromtimestamp(props['time']/1000,timezone.utc)
    t2=datetime.fromisoformat(g[1]+'+00:00')
    secs=abs((t-t2).total_seconds())
    a,b,c=map(math.radians,[lat,glat,glon-lon])
    km=12742*math.asin(math.sqrt(math.sin((a-b)/2)**2+math.cos(a)*math.cos(b)*math.sin(c/2)**2))
    if not (secs<30 and km<50 and t.date().isoformat()=='2024-04-02' and 23<lat<25 and 120<lon<123):
        raise ValueError('時間或震央差距過大，須人工確認')
    def record(url,when,x,y,z,mag,kind):
        return dict(source=url,taiwan_time=when.astimezone(timezone(timedelta(hours=8))).isoformat(),
                    longitude=x,latitude=y,depth_km=z,magnitude=mag,type=kind)
    return dict(event='2024 年 4 月 3 日花蓮地震',
                USGS=record(US,t,lon,lat,depth,props['mag'],'Mww'),
                GFZ=record(GF,t2,glon,glat,gdepth,float(g[10]),'Mw'),
                seconds=secs,epicentre_difference_km=round(km,2),depth_difference_km=abs(depth-gdepth),
                limitation='兩機構各自發布的震源解，可能共用測站。不能視為兩套完全獨立觀測，也不應平均規模或混用震央與深度。時間與距離門檻僅用於本事件初篩。')
if __name__=='__main__':
    with urlopen(US,timeout=35) as a,urlopen(GF,timeout=35) as b:
        print(json.dumps(compare(a.read(),b.read()),ensure_ascii=False,indent=2))
