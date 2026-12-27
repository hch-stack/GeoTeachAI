from pathlib import Path as P
import csv,json,re,hashlib
base='https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/'
idx=json.loads(P('index.json').read_text())
D={}
for t in idx['topics']:
 items=json.loads(P(t['file']).read_text())
 assert len(items)==t['count']
 for i in items:
  k=i['id']
  assert re.fullmatch('[A-Za-z0-9_-]+',k) and k not in D
  D[k]=i
catalog=list(csv.reader(open('catalog.csv',encoding='utf-8-sig')))[1:]
assert len(D)==len(catalog)==len(set(x[0] for x in catalog))
for k,title,topic,url in catalog:assert D[k]['title']==title and D[k]['links'][0]==url
intro=f"GeoTeachAI｜index.json｜{len(idx['topics'])} 類，{len(D)} 筆來源線索。索引筆數不可作為觀測值。\n"
lines=[intro,base+'index.json',base+'catalog.csv','每筆獨立網址為 '+base+'cards/編號.txt','先核對原站、地區、時間、單位及授權。無法查證時說明限制。未執行 Python 不可聲稱已製圖。']
samples={}
for p in sorted(P('samples').glob('*.csv')):
 rows=list(csv.reader(p.open(encoding='utf-8-sig')))[1:]
 assert all(r[r.index(p.stem)]==p.stem and D[p.stem]['links'][0] in r for r in rows)
 samples[p.stem]=[r[:4] for r in rows]
 assert len(set(r[0] for r in rows))==len(rows)
 assert len(rows)==dict(C49=29,C03=2,C04=3)[p.stem]
assert all(0<int(r[3])<=int(r[2]) and r[1]=='2025' for r in samples['C49'])
extras={'R3901':'IBGE 4714，變數 93，2022 年常住人口（人）。確認 26 州與聯邦區各一次。若無法讀取，下載官方 JSON 後用工具開啟。','C49':'同區同月底 65 歲以上人口合計 ÷ 同區總人口 × 100%。不可平均村里比率。'}
for k in samples:extras[k]=extras.get(k,'')+'固定教學快照（含授權與署名，不代表最新） '+base+'samples/'+k+'.csv'
P('cards').mkdir(exist_ok=True)
for k,i in D.items():
 s='\n'.join([k+' '+i['title'],*i['links'],extras.get(k,''),'連結為查詢線索，含說明或條款。查核原件的日期、單位和適用範圍，缺值不可補零。'])
 P('cards/'+k+'.txt').write_text(s+'\n')
 if k in ['C03','C04','C49','R3901','N36C','N36D','N36F','M-08']:lines.append(s)
P('start.txt').write_text('\n\n'.join(lines)+'\n')
for k,i in D.items():i['note']=extras.get(k,'')
template=P('tool.template').read_text()
for key,obj in [('CARDS',D),('SAMPLES',samples)]:
 template=template.replace('@@'+key+'@@',json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
P('GeoTeachAI.html').write_text(template)
