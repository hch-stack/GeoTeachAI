"""Run from this directory with path to pinned .dly station files and ghcnd-stations.txt."""
import sys,hashlib,calendar,csv,json
from pathlib import Path
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP

def derive(path, counts_only=False):
    months=defaultdict(dict)
    for r in path.read_text('ascii').splitlines():
        assert len(r)==269 and r[:11]==path.stem
        y,m,e=int(r[11:15]),int(r[15:17]),r[17:21]
        if not (1991<=y<=2020 and e in ('PRCP','TMAX','TMIN')):continue
        vals=[]
        for i in range(21,21+8*calendar.monthrange(y,m)[1],8):
            n,me,q,s=int(r[i:i+5]),*r[i+5:i+8]
            if n==-9999 or q!=' ' or s==' ':break
            if e=='PRCP':
                if me not in ' BDGFT' or n<0 or me=='T' and n:break
            elif me!=' ' or not -900<=n<=600:break
            vals.append(n)
        else:
            assert e not in months[y,m]
            months[y,m][e]=vals
    if counts_only:
        return [sum(len(v)==3 and all(a>=b for a,b in zip(v['TMAX'],v['TMIN'])) for (y,j),v in months.items() if j==m) for m in range(1,13)]
    rows=[];years={}
    for m in range(1,13):
        group={y:v for (y,j),v in months.items() if m==j and len(v)==3 and all(a>=b for a,b in zip(v['TMAX'],v['TMIN']))}
        if len(group)<27:return
        years[m]=sorted(group)
        def avg(fn):
            return float((sum(fn(v) for v in group.values())/Decimal(len(group))).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
        def temp(k):
            return avg(lambda v:Decimal(sum(v[k]))/(10*len(v[k])))
        rows.append([m,avg(lambda v:Decimal(sum(v['PRCP']))/10),avg(lambda v:sum(a>=10 for a in v['PRCP'])),temp('TMAX'),temp('TMIN'),len(group)])
    return rows,years

BASE='https://www.ncei.noaa.gov/pub/data/ghcn/daily/'
FIELDS=['month','precip_mm','wet_days','tmax_C','tmin_C','years_used']
LABELS=['月','平均月降水量（mm）','平均雨日（≥1 mm，天）','日最高溫平均（°C）','日最低溫平均（°C）','有效年數']
CREDIT='Menne et al. (2012), GHCN-Daily v3, NOAA NCDC, PRCP/TMAX/TMIN, 1991–2020, accessed 2026-12-28 UTC. https://doi.org/10.7289/V5D21VHZ · https://doi.org/10.1175/JTECH-D-11-00103.1'
LIMIT='每月三項每日皆完整才計入，至少 27 年。雨日為日降水 ≥1 mm，含雪水當量。最高、最低是日極值的平均。未均一化，僅代表本站，非官方常年值，不推斷氣候趨勢。'
def save(name,obj):
    Path(name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
def build(folder):
    pinned=json.loads(Path('provenance.json').read_bytes())
    def file(name):
        p=folder/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==pinned['sha256'][name],name
        return p
    stations={r[:11]:r for r in file('ghcnd-stations.txt').read_text().splitlines()}
    index=[]
    for k,(region,city) in sorted(pinned['labels'].items()):
        meta=stations[k]
        key='WX-'+k
        rows,years=derive(file(k+'.dly'))
        source=BASE+'all/'+k+'.dly'
        card=dict(id=key,title=city+' '+meta[41:71].strip()+'｜月降水量、雨日與日最高最低均溫',region=region,period='1991–2020',unit='mm、天、°C',count=12,source=source,license='NOAA NCEI GHCN-Daily v3 · Menne et al. (2012) · GeoTeachAI 計算，請署名引註',limit=LIMIT,csv='weatherplus/'+key+'.csv',json='weatherplus/'+key+'.json',lat=float(meta[12:20]),lon=float(meta[21:30]))
        index.append(card)
        save(key+'.json',dict(**card,station=k,altitude_m=float(meta[31:37]),fields=FIELDS,labels=LABELS,rows=rows,years=years,credit=CREDIT,source_sha256=pinned['sha256'][k+'.dly']))
        with open(key+'.csv','w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['station','lat','lon','period',*FIELDS,'source','credit'])
            w.writerows([[k,card['lat'],card['lon'],card['period'],*r,source,CREDIT] for r in rows])
    save('index.json',index)
if __name__=='__main__':build(Path(sys.argv[1]))
