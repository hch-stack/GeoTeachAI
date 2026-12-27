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
meta={}
for p in sorted(P('samples').glob('*.csv')):
 rows=list(csv.reader(p.open(encoding='utf-8-sig')))[1:]
 assert all(r[r.index(p.stem)]==p.stem and D[p.stem]['links'][0] in r for r in rows)
 k=p.stem
 unit={'C03':'人','C49':'%'}.get(k,rows[0][4])
 year=rows[0][1 if k=='C49' else 2]
 meta[k]=[year,unit,D[k]['links'][0].split('/')[-1]]
 samples[p.stem]=[r[:4] for r in rows]
 assert len(set(r[0] for r in rows))==len(rows)
 assert len(rows)==dict(C49=29,C03=2).get(p.stem,3)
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
import html
assert set(json.loads(P('districts.json').read_text()))=={r[0] for r in samples['C49']}
meta['R3901']=['2022','人','IBGE 4714/93']
site='https://hch-stack.github.io/GeoTeachAI/'
idx.update(snapshots=['samples/'+k+'.csv' for k in samples],routes='routes.json',pages='data/{id}.html')
P('index.json').write_text(json.dumps(idx,ensure_ascii=False,indent=2)+'\n')
routes={k:{typ:site+'?id='+k+'&year='+v[0]+'&chart='+typ for typ in (['map','bar','scatter'] if k=='C49' else ['bar'])} for k,v in meta.items()}
P('routes.json').write_text(json.dumps(routes,indent=2)+'\n')
P('data').mkdir(exist_ok=True)
esc=html.escape
def page(name,content):
 return f'<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(name)}｜GeoTeachAI</title><style>body{{max-width:760px;margin:5% auto;padding:16px;font:18px/1.7 system-ui;overflow-wrap:anywhere;color:#143941}}a{{color:#006854}}li{{margin-bottom:12px}}pre{{white-space:pre-wrap}}</style><h1>{esc(name)}</h1>'+content+'</html>'
directory=[]
for k,i in D.items():
 name=k+' '+i['title']
 directory.append(f'<li><a href="data/{k}.html">{esc(name)}</a></li>')
 body='<a href="../">地理教學 AI</a> · <a href="../directory.html">全部主題</a> · <a href="../cards/'+k+'.txt">複製純文字</a>'
 if k in samples:
  body+=f'<p><a href="../samples/{k}.csv">下載 {meta[k][0]} 年 CSV，含署名、授權與限制</a></p>'
  body+='<pre>'+esc(('行政區 年底 總人口 65歲以上人口（人）' if k=='C49' else '地區 代碼 年份 數值（'+meta[k][1]+'）')+'\n'+'\n'.join(' '.join(r) for r in samples[k]))+'</pre>'
 for typ,url in routes.get(k,{}).items():
  body+='<p><a href="../?'+esc(url.split('?')[1])+'">用 Python 畫'+dict(map='行政區圖',bar='長條圖',scatter='散布圖')[typ]+'</a></p>'
 body+='<p>'+esc(i['note'])+'</p><h2>資料來源與相關連結</h2><ol>'+''.join('<li><a href="'+esc(u)+'">'+esc(u)+'</a></li>' for u in i['links'])+'</ol><p>請核對來源機關、日期、地區、單位和使用條款。連結可能是說明頁或查詢範例，缺值不得當成零。</p>'
 P('data/'+k+'.html').write_text(page(name,body))
P('directory.html').write_text(page('地理資料目錄',intro+'<ol>'+''.join(directory)+'</ol>'))
P('ai.html').write_text(page('GeoTeachAI · AI 資料入口',intro+'<p><a href="index.json">完整索引</a> · <a href="directory.html">所有資料卡</a> · <a href="routes.json">可製圖網址</a></p>先核對資料卡和原站。不能執行 Python 時請原樣提供對應網址，請老師點開後在瀏覽器執行。<ul>'+''.join(f'<li><a href="data/{k}.html">{k} {esc(D[k]["title"])}</a> · {esc(D[k]["links"][0])}</li>' for k in dict.fromkeys(['C49','R3901','N36C','N36D','N36F','M-08',*meta]))+'</ul>'))
page_ai=P('ai.html')
page_ai.write_text(page_ai.read_text().replace('</html>','<h2>可直接交給教師的 Python 製圖連結</h2><ol>'+''.join(f'<li>{k} {esc(D[k]["title"])} {typ} <a href="{esc(u)}">{esc(u)}</a></li>' for k,types in routes.items() for typ,u in types.items())+'</ol></html>'))
P('sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+site+x+'</loc></url>' for x in ['','ai.html','directory.html']+['data/'+k+'.html' for k in D])+'</urlset>')
P('.nojekyll').touch()
template=P('tool.template').read_text()
for key,obj in [('CARDS',D),('SAMPLES',samples),('META',meta),('DISTRICTS',json.loads(P('districts.json').read_text()))]:
 template=template.replace('@@'+key+'@@',json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
for name in ['GeoTeachAI.html','index.html']:P(name).write_text(template)
