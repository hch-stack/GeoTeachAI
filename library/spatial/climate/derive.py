"""python climate/derive.py ghcnm.tavg.latest.qcf.tar.gz
NOAA NCEI, GHCNm v4 adjusted, Menne et al. 2018. Derived climatologies, not an official normal."""
import json,tarfile,csv,hashlib,sys,math
from pathlib import Path
from decimal import Decimal,ROUND_HALF_EVEN
from collections import defaultdict
def write(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
src='https://www.ncei.noaa.gov/pub/data/ghcn/v4/'
t=tarfile.open(sys.argv[1])
inv,dat=sorted(t.getnames(),reverse=True)
assert inv.endswith('.qcf.inv') and dat.endswith('.qcf.dat')
stations={}
for row in t.extractfile(inv):
    k=row[:11].decode()
    assert k not in stations
    stations[k]=[float(row[12:20]),float(row[21:30]),float(row[31:37]),row[38:68].decode('ascii').strip().replace('_',' ')]
data=defaultdict(dict)
for r in t.extractfile(dat):
    k=r[:11].decode()
    y=int(r[11:15])
    if not 1991<=y<=2020:continue
    assert r[15:19]==b'TAVG' and y not in data[k]
    data[k][y]=[int(r[i:i+5]) if r[i+6:i+7]==b' ' and r[i:i+5]!=b'-9999' else None for i in range(19,115,8)]
cells={}
for k,d in sorted(data.items()):
    lat,lon,h,name=stations[k]
    if not name or abs(lat)>90 or abs(lon)>180:continue
    monthly=[[d[y][m] for y in d if d[y][m] is not None] for m in range(12)]
    rank=min(map(len,monthly)),sum(map(len,monthly))
    if rank[0]<27:continue
    cell=(math.floor(lat),math.floor(lon))
    if cell not in cells or rank>cells[cell][0]:cells[cell]=rank,k,monthly
index=[]
for cell,(rank,k,months) in sorted(cells.items()):
    lat,lon,h,name=stations[k]
    key='TN-'+k
    assert k.replace('-','').replace('_','').isalnum()
    obj=dict(id=key,title=name+'｜逐月平均氣溫',region=k[:2],period='1991–2020',unit='°C',count=12,source=src,license='NOAA NCEI GHCNm v4 QCF · Menne et al. (2018) · 本站衍生統計',limit='每月最少 27 個有效年份。均一化資料，非官方常年值或面平均。位置以測站目錄為準。',csv='climate/'+key+'.csv',json='climate/'+key+'.json',lat=lat,lon=lon)
    index.append(obj)
    rows=[[i+1,float((Decimal(sum(m))/(100*len(m))).quantize(Decimal('0.01'),rounding=ROUND_HALF_EVEN)),len(m)] for i,m in enumerate(months)]
    assert all(-90<r[1]<60 and 27<=r[2]<=30 for r in rows)
    fields=['month','mean_C','years_used']
    with open(obj['csv'],'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['station','lat','lon','period',*fields]);w.writerows([[k,lat,lon,obj['period'],*r] for r in rows])
    write(obj['json'],dict(**obj,station=k,altitude_m=None if h==-999 else h,fields=fields,rows=rows,credit='Menne et al. 2018 https://doi.org/10.1175/JCLI-D-18-0094.1',version=dat))
write('climate/index.json',index)
write('climate/provenance.json',dict(source=src+'ghcnm.tavg.latest.qcf.tar.gz',version=dat,sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),method='1991-2020. Reject missing or nonblank QC flags. Within each 1 degree grid cell select the station with highest minimum valid month count, then total, then lowest ID. Each month at least 27 years. Station country prefix is FIPS, not ISO. Latitude/longitude are from inventory. Derived averages only, no raw redistribution.',reference=src+'readme.txt'))
print(len(index))
