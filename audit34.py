"""Compare CODIS-derived 2025 daily and monthly files without accepting flagged observations."""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import csv,json,sys

def check(daily,monthly):
    def read(p):
        with p.open(encoding='utf-8-sig') as f:return [r for r in csv.DictReader(f) if r[''].startswith('2025-09-')]
    rows=[]
    for site in json.loads(Path('spatial/month32.json').read_bytes())['sites']:
        code=site['id']
        d=daily/(code+'_2025_daily.csv')
        m=monthly/(code+'_2025_monthly.csv')
        if not d.exists() or not m.exists():continue
        days,month=read(d),read(m)
        if len(month)!=1:continue
        flag='Precipitation.Accumulationf'
        flagged=[r[''][-2:] for r in days if r.get(flag) not in ('','0','0.0')]
        vals=[Decimal(r['Precp']) for r in days if r['Precp'] and 0<=float(r['Precp'])<=2500]
        complete=len(vals)==len(days)==30 and {r[''] for r in days}=={f'2025-09-{i:02}' for i in range(1,31)}
        rain=month[0]['Precp']
        verdict='資料不足'
        if complete and rain and float(rain)>=0:verdict='數值相符' if sum(vals)==Decimal(rain) else '數值不同'
        rows.append([code,month[0][flag],','.join(flagged),len(vals),verdict])
    return rows
if __name__=='__main__':
    rows=check(Path(sys.argv[1]),Path(sys.argv[2]))
    with open('spatial/rain-audit34.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['站號','2025年9月月報旗標','日報旗標日（含缺欄）','範圍內數值日數','含旗標同源加總核對（不表示可用）'])
        w.writerows(rows)
    print(len(rows),Counter(r[-1] for r in rows),Counter(r[2] for r in rows).most_common(3))
