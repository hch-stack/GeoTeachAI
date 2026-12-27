"""Rebuild from CODIS station_list saved as stations and pinned monthly CSVs in argv[1]."""
import csv,json,sys
from pathlib import Path
from collections import Counter
from calendar import monthrange
def build(root):
    meta=next(g['item'] for g in json.loads((root/'stations').read_bytes())['data'] if g['stationAttribute']=='auto')
    sites=[]
    counts=Counter()
    for s in json.loads(Path('spatial/weather31.json').read_bytes())['sites']:
        code=s['id']
        matches=[a for a in meta if a['stationID']==code and a['stationName']==s['name'] and abs(float(a['longitude'])-s['lon'])<=.001 and abs(float(a['latitude'])-s['lat'])<=.001]
        if len(matches)!=1:
            counts['unmatched']+=1
            continue
        a=matches[0]
        row={k:s[k] for k in ('id','name','lon','lat')}
        row['county']=a['countryName'].replace('台','臺')
        row['months']={}
        for y in (2023,2024,2025):
            path=root/f'{code}_{y}_monthly.csv'
            rows=list(csv.DictReader(path.open(encoding='utf-8-sig'))) if path.exists() else []
            assert len(set(r[''] for r in rows))==len(rows)
            for r in rows:
                month=r[''][:7]
                assert r['']==month+'-01' and month.startswith(str(y))
                if r['']<a['stationStartDate'] or (a['stationEndDate'] and month+'-'+str(monthrange(y,int(month[-2:]))[1])>a['stationEndDate']):continue
                vals=[]
                for k,flag,lo,hi in [('Precp','Precipitation.Accumulationf',0,5000),('Tx','AirTemperature.Meanf',-35,45),('WS','WindSpeed.Meanf',0,80)]:
                    try:v=float(r[k])
                    except (ValueError,TypeError):v=None
                    if v is None or not lo<=v<=hi or r.get(flag) not in ('','0','0.0'):
                        v=None
                    else:counts[k]+=1
                    vals.append(v)
                if any(v is not None for v in vals):row['months'][month]=vals
        if row['months']:sites.append(row)
    d=dict(source='中央氣象署 CODIS 月報，經 Raingel/historical_weather 整理。同源，非獨立觀測。',official='https://codis.cwa.gov.tw/StationData',metadata='https://codis.cwa.gov.tw/api/station_list',terms='https://www.cwa.gov.tw/V8/C/information.html',csv='https://raw.githubusercontent.com/Raingel/historical_weather/06a923ffbbd014a49b3f659f52fe85627ab5fc8d/data/{id}/{id}_{year}_monthly.csv',fields=['月雨量 mm','月均溫 °C','月均風速 m/s'],limits='從前版 451 站比對站名、站號、座標差 ≤0.001 度及有效期間。2023–2025 月報非氣候常態。非零旗標、異常值、缺列及 null 不採用。月報不能保證每日皆有觀測。',sites=sites)
    Path('spatial/month32.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
    folder=Path('spatial/monthly')
    folder.mkdir(exist_ok=True)
    index=[]
    for county in sorted(set(r['county'] for r in sites)):
        group=[s for s in sites if s['county']==county]
        for i in range(0,len(group),10):
            part=group[i:i+10]
            name=part[0]['id']+'.json'
            (folder/name).write_text(json.dumps(dict(d,sites=part),ensure_ascii=False,separators=(',',':')))
            index.append(f"{county} {len(part)} 站 "+' '.join(s['id']+s['name'] for s in part)+' https://hch-stack.github.io/GeoTeachAI/spatial/monthly/'+name)
    (folder/'index.txt').write_text('同縣市可能分多檔，請取齊後再比較。缺月不可補零。2025 年 9 月旗標待查，不做該年年雨量比較。\n'+'\n'.join(index)+'\n')
    print(len(sites),sum(len(s['months']) for s in sites),counts,Counter(s['county'] for s in sites))
if __name__=='__main__':build(Path(sys.argv[1]))
