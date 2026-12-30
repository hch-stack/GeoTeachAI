"""Independent fixed-width daily audit, no imports from the builder."""
from datetime import date,timedelta
from fractions import Fraction
from pathlib import Path
import csv,json,hashlib,sys

def check(folder,live=False):
    get=lambda n:json.loads(Path(n).read_bytes())
    count=0
    sources=get('provenance.json')['sha256']
    for c in get('index.json'):
        raw=folder/(c['id'][3:]+'.dly')
        card=get(c['id']+'.json')
        assert card['source_sha256']==sources[raw.name]
        if sources[raw.name]!=hashlib.sha256(raw.read_bytes()).hexdigest():
            if not live:raise ValueError(raw.name+' 原始檔已變動')
            print(raw.name,'完整檔案已變動，逐日重算 1991–2020 資料')
        assert card['station']==raw.stem and all(c[k]==card[k] for k in c)
        with open(c['id']+'.csv',encoding='utf-8-sig') as f:
            csvrows=list(csv.DictReader(f))
        assert len(csvrows)==len(card['rows'])==12
        by_month={}
        for line in raw.read_bytes().splitlines():
            kind=line[17:21].decode()
            if b'1991'<=line[11:15]<=b'2020' and kind in ('PRCP','TMAX','TMIN'):
                assert line[:11].decode()==raw.stem
                key=(int(line[11:15]),int(line[15:17]),kind)
                assert key not in by_month
                by_month[key]=line[21:]
        for m,(r,rec) in enumerate(zip(card['rows'],csvrows),1):
            assert list(map(float,[rec[k] for k in card['fields']]))==r and r[0]==m
            valid={}
            for year in range(1991,2021):
                dt=date(year,m,1)
                rain=days=hi=lo=n=0
                while dt.month==m:
                    pos=8*(dt.day-1)
                    vals=[]
                    for e in ('PRCP','TMAX','TMIN'):
                        obs=by_month.get((year,m,e),b'')[pos:pos+8]
                        if not obs or obs[6:7]!=b' ' or obs[7:]==b' ':break
                        val=int(obs[:5]);flag=chr(obs[5])
                        if e=='PRCP':
                            if val<0 or flag not in {' ','B','D','F','G','T'} or flag=='T' and val!=0:break
                        elif flag!=' ' or val < -900 or val>600:break
                        vals.append(val)
                    if len(vals)!=3 or vals[1]<vals[2]:break
                    rain+=vals[0];days+=int(vals[0]>=10)
                    hi+=vals[1];lo+=vals[2];n+=1
                    dt+=timedelta(days=1)
                else:
                    valid[year]=[Fraction(rain,10),days,Fraction(hi,10*n),Fraction(lo,10*n)]
                    count+=n
            assert list(valid)==card['years'][str(m)] and len(valid)==r[-1]>=27
            for i in range(4):
                val=Fraction(sum(t[i] for t in valid.values()),len(valid))*100
                check=(1 if val>=0 else -1)*int(abs(val)+Fraction(1,2))/100
                assert r[1+i]==check,(raw,m,i,r[1+i],check)
    print('PASS',count,'station days')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('請啟用檢查')
    check(Path(sys.argv[1]),sys.argv[2:]==['--live'])
