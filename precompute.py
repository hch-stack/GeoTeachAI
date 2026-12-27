"""Generate the offline AI answers from pinned spatial inputs."""
from spatial import analyze as g, lab
from pathlib import Path
import json,csv

def publish(site):
    root=Path('spatial')
    base=site+'spatial/'
    d=dict(summary=[],events={},sha256={k:g.INDEX[k]['sha256'] for k in ['coasts','plates','quakes','volcano']},
           method='球面半徑 6371.0088 km，事件位置到 PB2002 最近線段，含門檻，以未四捨五入距離計。',sources=base+'layers.json')
    text=['GeoTeachAI 全球事件與板塊邊界｜請標示本站預先統計，勿宣稱自行執行。',d['method'],
          '規模至少 6 的地震按 UTC，使用震央不計深度。重大噴發為歷史紀錄子集，重複噴發分次計，不是火山座數。距離不證明成因。',
          '原始資料、署名與限制 '+d['sources'],'逐筆資料 '+base+'results.json',
          '選相同題目與門檻的連結給教師，按鈕會用 Python 重新分類繪圖。']
    for key in lab.TOPICS:
        rows=list(g.select(key,['plates']))
        if key=='quakes':
            for r in rows:r['year']=int(r['utc'][:4])
        assert len(rows)==g.INDEX[key]['count']==len(set(r['id'] for r in rows))
        d['events'][key]=rows
        with (root/(key+'-distance.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            fields=['id','year','lon','lat','plates_km']+(['utc','mag','mag_type','depth_km'] if key=='quakes' else ['volcano_id'])
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
            w.writeheader();w.writerows(rows)
        text+=['',lab.TOPICS[key]+' · '+g.INDEX[key]['credit'],base+key+'-distance.csv']
        for y in ['all']+([str(i) for i in range(2020,2025)] if key=='quakes' else []):
            for km in lab.KM:
                a,_=lab.classify(rows,key,y,km)
                d['summary'].append(a)
                text.append(f'{lab.PERIOD[key] if y=="all" else y} ≤{km} km　{a["near"]}/{a["total"]} 起（{a["percent"]}%） '+base+f'lab.html?topic={key}&year={y}&km={km}')
    (root/'results.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
    (root/'summary.txt').write_text('\n'.join(text)+'\n')
    return d['summary'][1]
if __name__=='__main__':publish('https://hch-stack.github.io/GeoTeachAI/')
