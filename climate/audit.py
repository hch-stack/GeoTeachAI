import sys
import json,collections,csv,glob,math,statistics
from decimal import Decimal,ROUND_HALF_EVEN
from pathlib import Path
i=collections.defaultdict(lambda: [list() for _ in range(12)])
inv={}
for line in open(glob.glob(sys.argv[1]+'/*/*.inv')[0]):
 id,lat,lon,h,*name=line.split()
 inv[id]=[float(lat),float(lon),float(h),' '.join(name).replace('_',' ')]
qc=collections.Counter()
for line in open(glob.glob(sys.argv[1]+'/*/*.dat')[0]):
 if not '1991'<=line[11:15]<='2020':continue
 assert line[15:19]=='TAVG'
 for m in range(12):
  record=line[19+m*8:27+m*8]
  v=int(record[:5])
  qc[record[6]]+=1
  if v!=-9999 and record[6]==' ':i[line[:11]][m].append(v)
chosen={}
for k,obs in i.items():
 lat,lon,h,name=inv[k]
 n=min(map(len,obs))
 if n>=27 and name and abs(lat)<=90 and abs(lon)<=180:
  cell=(math.floor(lat),math.floor(lon))
  priority=(-n,-sum(map(len,obs)),k)
  chosen[cell]=min(priority,chosen.get(cell,priority))
idx=json.load(open('climate/index.json'))
assert {r['id'][3:] for r in idx}=={v[-1] for v in chosen.values()}
print('Selected',len(chosen),'of candidates',len(i),qc)
different=0; biased=0
for r in idx:
 j=json.load(open(r['json']))
 k=r['id'][3:]; lon,lat=r['lon'],r['lat']
 assert (lat,lon)==tuple(inv[k][:2])
 assert j['altitude_m']==(inv[k][2] if inv[k][2]!=-999 else None)
 rows=list(csv.reader(open(r['csv'],encoding='utf-8-sig')))[1:]
 assert len(rows)==12==len(j['rows'])
 for m,c in enumerate(rows):
  vals=i[k][m]
  assert c[:4]==[k,str(lat),str(lon),'1991–2020']
  mth,temp,yrs=j['rows'][m]; assert [mth,temp,yrs]==list(map(float,c[4:]))
  assert mth==m+1 and yrs==len(vals)
  assert abs(temp-statistics.mean(vals)/100)<.005001
  expected=(Decimal(sum(vals))/len(vals)/100).quantize(Decimal('.01'),rounding=ROUND_HALF_EVEN)
  if Decimal(str(temp))!=expected:
   different+=1
   if different<4:print(k,m+1,temp,expected)
print('rounding',different)
assert different==0
print('TW',[(k,min(map(len,v))) for k,v in i.items() if k.startswith('TW')])
print('covered',collections.Counter(r['region'] for r in idx).most_common(10))
