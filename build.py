from source_policy import POLICY
from pathlib import Path as P
import csv,json,re,hashlib
from library_contract import restrictions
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
from html import escape as esc
from urllib.parse import urlencode
import chart
site='https://hch-stack.github.io/GeoTeachAI/'
def dump(path,obj):P(path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
def link(url,name):return '<a href="'+esc(url)+'">'+esc(name)+'</a>'
charts={'coordinates':'經緯網與定位圖','map':'分層設色圖','symbol':'比例符號圖','climate':'氣候圖','radius':'範圍計數','points':'點位分布圖','bar':'長條圖','line':'折線圖','scatter':'散布圖','pyramid':'人口金字塔'}
S={};R=[];routes={};tags={}
for t in idx['topics']:
 for d in json.loads(P(t['file']).read_text()):tags[d['id']]=P(t['file']).stem
for i in D.values():
 k=i['id'];i.update(topic=tags[k],url=site+'data/'+k+'.html',access='source')
for p in sorted(P('samples').glob('*.csv')):
 k=p.stem
 h,*rows=csv.reader(p.open(encoding='utf-8-sig'))
 assert all(len(r)==len(h) and r[-7]==k and r[-3].split()[0] in D[k]['links'] and r[-2] and r[-1] for r in rows)
 S[k]=[r[:-7] for r in rows]
 D[k].update(access='csv',csv=site+str(p),period=rows[0][-6],unit=rows[0][-5],limit=rows[0][-4],terms=rows[0][-2],fields=h[:-7],count=len(rows))
 dump('api/'+k+'.json',S[k])
D['R3901'].update(access='live',period='2022',unit='人',limit='IBGE 4714 變數 93，26 州及聯邦區各一次，前五州排除聯邦區。第二入口 SIDRA 與主入口同源，跳過欄名列，依 D1C 去重，加總 V，州排名排除 53。')
verified=json.loads(P('api/verified.json').read_text())
evidence=json.loads(P('api/evidence.json').read_text())
assert set(verified)|set(evidence)<=set(S) and len(S)==393
for k,e in evidence.items():
 assert e['count']==len(S[k]) and e['csv_sha256']==hashlib.sha256(P('samples/'+k+'.csv').read_bytes()).hexdigest()
 D[k]['evidence']=e
counties=json.loads(P('geo/county.json').read_text())
assert len({r[0] for r in S['C08']})==len(S['C08'])==368
assert {r[0] for r in S['C08']}=={r[1] for r in json.loads(P('geo/town.json').read_text())}
assert {tuple(i) for i in S['C49']}=={tuple(i) for i in S['C08'] if i[0].startswith('臺中市')}
assert {r[0][:3] for r in S['C08']}=={r[1] for r in counties}
assert sum(int(r[2]) for r in S['C08'])==23299132
def add(k,year,typ,title,credit,geo='',meta=None,**settings):
 params=dict(id=k,year=str(year),chart=typ,**settings)
 url=site+'?'+urlencode(params)
 record=dict(params=params,title=title,credit=credit,url=url,geo=geo,meta=meta)
 R.append(record)
 routes.setdefault(k,{}).setdefault(typ,url)
for k,rows in S.items():
 d=D[k]
 if 'crop' in d:
  c=d['crop'];scale=c['scale']
  for col in [2,3]:
   field,unit=d['fields'][col].split('_')
   title='2025 '+c['name']+'｜各'+('縣市' if scale=='county' else '鄉鎮市區')+field+'（'+unit+'）'
   add(k,2025,'symbol',title,'農業部農糧署 · 農情報告資源網 · 民國114年全年作 · '+k,scale,
       meta=dict(crop=True,column=col,field=field,crop_unit=unit,limit=d['limit'],count=len(rows)),metric=field,scale=scale)
  continue
 if k in evidence:
  e=evidence[k];typ=e['kind']
  credit=e.get('agency','Natural Earth')+' · '+str(e.get('dataset','public domain'))+' · '+k
  def offer(year,kind,title,geo='',**params):
   add(k,year,kind,title,credit,geo,meta={'lesson':typ,'limit':d['limit']},**params)
  if 'plot' in e:
   kind={'profile':'line','trend':'line','bars':'bar','point':'coordinates'}[typ]
   columns={'C06':[1,2,3,4],'A3701':[1,2],'G-NT04':[1,2,3,4],'C55':[1,2],'C66':[1,2,3],'C58':[1,2]}.get(k,[e['column']])
   for col in columns:
    field=d['fields'][col]
    title=e['plot']
    if k=='C06':title=field+'逐月人次'
    if k=='G-NT04':title=field+'總懸浮微粒（微克／立方公尺）'
    if k=='A3701' and col==2:title='臺北附近格點日降水達50毫米日數'
    if k=='C55' and col==2:title='臺中市公車核定路線數（條）'
    if k=='C66':title='縣市戶籍'+field+'（人）'
    if k=='C58' and col==2:title='國家風景區國際觀光客推估（人次）'
    offer('snapshot' if typ in ['profile','point'] else d['period'].replace(' 至 ','-'),kind,('' if typ in ['profile','point'] else d['period']+'｜')+title,**({'metric':field} if len(columns)>1 else {}))
    R[-1]['meta'].update(column=col)
  elif typ=='compare':
   title={'C76':'各縣市作物種植家數','C77':'各縣市稻作經營規模','C78':'各縣市耕作地與水源','C21':'水庫用水占比','C54':'臺中市有機農作物','C43':'臺中市蔬菜生產'}.get(k,d['title'])
   years='2020' if k in ('C76','C77','C78') else '2025-12' if k in ('C56','C57') else '2025'
   options={'C43':[5],'C54':[4]}.get(k,list(range(2,len(d['fields']))))
   for column in options:
    for place in (sorted(set(r[2] for r in rows)) if k=='C43' else ['戶','公頃'] if k=='C54' else ['']):
     metric=d['fields'][column] if k!='C54' else place
     unit='%' if '百分比' in metric else '公斤' if k=='C43' else place if k=='C54' else '公斤' if k in ['C45','C46'] else d['unit']
     label=metric if unit in metric else metric+'（'+unit+'）'
     offer(years,'bar',years+'｜'+title+' · '+(place if k=='C43' else '')+label,metric=metric,**({'place':place} if k=='C43' else {}))
     R[-1]['meta'].update(column=column,place=place)
  elif typ=='density':
   offer(d['period'][:4],'map',d['period']+'｜臺灣鄉鎮市區人口密度（人／平方公里）','town',method='quantile',scale='town')
  elif typ=='zone':
   for name in dict.fromkeys(r[0].split('_')[0] for r in rows):
    offer(2025,'bar','2025 年｜'+name+' · 計畫分區面積（公頃）',place=name)
  elif typ=='factory':offer('1968-2025','line','臺北市｜1968–2025 年底登記現有工廠家數')
  elif typ=='vital':offer('2018-04','bar','2018 年 4 月｜縣市自然增減（出生登記減死亡登記，人）')
  elif typ=='labor':
   for name in d['fields'][1:]:offer('2023-11','bar','2023 年 11 月｜六都外籍勞工 · '+name+'（人）',metric=name)
  elif typ=='rice':offer(2025,'bar','2025 年臺中市各區水稻產量（糙米公斤）')
  elif typ=='river':offer('undated','scatter','水利署｜主流長度與流域面積 · 原表未指定觀測年')
  else:offer('snapshot','coordinates',d['title']+' · 經緯度示意')
 elif k in verified:
  codes=verified[k]['codes']
  years=sorted({r[2] for r in rows})
  credit='WDI · CC BY 4.0 · '+k+' · '
  if k.startswith('RG'):
   for country,place in sorted({(r[1],r[0]) for r in rows}):
    part=[r for r in rows if r[1]==country]
    assert sorted(r[2] for r in part)==years
    for j,code in enumerate(codes):
     field=d['fields'][3+j]
     add(k,years[0]+'-'+years[-1],'line',place+'｜'+field,credit+code,meta=dict(years=years,column=j+3,place=place,field=field),country=country,metric=code)
    add(k,years[0]+'-'+years[-1],'scatter',place+'｜雙指標逐年比較',credit+' / '.join(codes),meta=dict(years=years,place=place,fields=d['fields'][3:]),country=country)
  else:
   assert len(years)==1
   title=d['title']+'（'+d['unit']+'） · '+years[0]
   if k not in {'C68','C69','C94','C96','C97','C98','D109','D110','D121','D122'}:add(k,years[0],'map',title,credit+codes[0],'world',meta={'unit':d['unit']},method='quantile')
   for n in ([3] if k=='C68' else [5,10]):
    add(k,years[0],'bar',title+(' · 有值前'+str(n)+'名' if k!='C68' else ''),credit+codes[0],meta={'unit':d['unit']},top=str(n))
 elif k in ['C08','C41','C42']:
  for y in sorted({r[1] for r in rows}):
   for level,county in [('county','')]+([('town','')]+[('town',r[1]) for r in counties] if k=='C08' else []):
    region=county or ('臺灣 22 縣市' if level=='county' else '臺灣 368 鄉鎮市區')
    settings={'scale':level}
    if county:settings['county']=county
    src='內政部戶政司 '+k+' · '+y+' 年底戶籍人口 · 界線年份與統計時間不同，僅供比較'
    for m,n in [('fixed','固定級距'),('quantile','分位數')]:
     add(k,y,'map',f'{region}｜{y} 年底高齡人口比例（%）· {n}',src,level,method=m,**settings)
    for a,n in [('total','總人口'),('age65','65 歲以上人口')]:
     add(k,y,'symbol',f'{region}｜{y} 年底{n}（人）',src,level,metric=a,**settings)
 elif k=='C02':
  for m,n in [('fixed','固定級距'),('quantile','分位數')]:
   add(k,2022,'map','世界各經濟體｜2022 年 65 歲以上人口比例（%）· '+n,'World Bank WDI · SP.POP.65UP.TO.ZS · CC BY 4.0 · C02','world',method=m)
 elif k.startswith('CL'):
  for place in dict.fromkeys(r[0] for r in rows):
   add(k,'2001-2025','climate',place+'｜2001–2025 年格網氣候圖','NASA POWER · MERRA-2 · CC BY 4.0 · '+k,place=place)
 elif k=='EQ01':
  add(k,2026,'points','全球顯著地震｜2026-12-26 UTC 近一個月摘錄','USGS · significant_month · EQ01','world')
  for row in rows:
   for dist in ['500','2000','5000']:
    add(k,2026,'radius','震央附近的顯著事件｜2026-12-26 快照 · '+row[0]+' · '+dist+' km','USGS · EQ01 · 近一個月顯著事件 mww 子集',center=row[0],km=dist)
 elif k=='C49':
  for typ,label in [('map','高齡人口比例'),('bar','高齡人口比例前五區'),('scatter','總人口與高齡人數')]:
   add(k,2025,typ,'臺中市｜2025 年底'+label,'內政部戶政司 · 77132 · C49','districts' if typ=='map' else '')
 else:
  year=rows[0][2];assert all(r[2]==year for r in rows)
  add(k,year,'bar',d['title']+' · '+year,'World Bank WDI · '+k,meta=[d['title'],year,d['unit'],d['links'][0].split('/')[-1]])
add('R3901',2022,'bar','巴西｜2022 普查人口前五州','IBGE · 4714 · 93 · R3901')
assert len(set(r['url'] for r in R))==len(R)
for k in routes:
 entries=[r for r in R if r['params']['id']==k]
 D[k]['charts']=site+'api/'+k+'-links.json';dump('api/'+k+'-links.json',entries)
D['C49']['static_map']=site+'C49.svg'
dump('routes.json',routes);dump('api/charts.json',R);dump('api/cards.json',D)
groups={P(t['file']).stem:t['topic'] for t in idx['topics']}
def group(k):
 if k.startswith('ZE'):return 'land'
 if k in ('A3701','G-GE5106'):return 'climate'
 if k in ('C55','C06','C58','C66','C22','T04','G-NT04','T3903'):return 'taiwan'
 if k.startswith('CL') and k in S:return 'climate'
 if k in ['C08','C41','C42','C49']:return 'taiwan'
 if tags[k]=='other':
  prefix=re.split('[0-9]',k)[0]
  for group_id,series in {'taiwan':['G-LT','G-NT','G-TN','G-TW','T'],'livelihood':['G-CR','G-QC'],'climate':['G-NC'],'maps':['PH','G-HM','G-A','G-L','G-CT','G-SAT'],'land':['G-B','G-EQ','G-K','G-SG'],'water':['G-D','G-OC'],'people':['G-SI','G-WB'],'culture':['G-WD','G-WG','G-J']}.items():
   if prefix in series:return group_id
  for gid,pat in [('climate','颶風|雨量|颱風|氣溫|高溫|氣候|溫差|降雨'),('water','流量|流域|海平面|海峽|湖泊|海岸|水庫'),('land','土石流|地震|震央|火山|板塊'),('people','人口|扶養|死亡率|出生率|都市化|難民|普查'),('economy','貨運|航空|觀光|旅遊|匯率|美元|貿易|工業|所得|通膨|消費者物價'),('livelihood','穀物|肥料|發電|作物|能源|用電|農業|電力'),('ecology','植被|植物|動物|空氣品質|森林'),('maps','經緯|底圖|投影|位置|製圖'),('culture','歷史|宗教|文化|經卷|憲章|中世紀|戰爭|戰鬥')]:
   if re.search(pat,D[k]['title']):return gid
 return tags[k]
for k,d in D.items():
 d['browse']=group(k)
 if k in routes:d['ready']=site+'api/ready/'+k+'.json'
dump('api/cards.json',D)
for t in idx['topics']:
 key=P(t['file']).stem;t['browse_page']=site+'topics/'+key+'.html'
 t['browse_list']=site+'api/topic-'+key+'.json'
 items=[d for k,d in D.items() if group(k)==key];t['browse_count']=len(items)
 dump('api/topic-'+key+'.json',items)
extra={key:site+'api/'+key+'.json' for key in ['evidence','regions','comparison','verified','wmts','options']}
import table_packets
table_packets.publish(D,S,R,site,dump)
extra['official_selection']=site+'official/finder.json'
extra['tables']=site+'api/tables.json'
extra['brazil_summary']=site+'api/R3901-summary.json'
import map_packets
map_packets.publish(D,S,R,site,dump)
import ready
ready.publish(D,R,groups,site,dump)
import atlas45
atlas45.build()
ready.text_entry(site)
import review_cards
review_info=review_cards.publish(D,site)
extra["review"]=site+"review/index.json"
extra["spatial"]=site+"spatial/README.txt"
extra["methods"]=site+"spatial/methods.json"
extra["second"]=site+"review/second.json"
import inquiry_pages
inquiry_pages.publish(site)
extra["inquiry"]=site+"inquiry/index.json"
import guide28
from spatial import nature
nature.build(site+'spatial/')
short_topics=guide28.publish(D,groups,site)
extra.update(short_guide=site+'guide/start.txt',short_topics=site+'guide/index.json',nature=site+'spatial/nature.txt',nature_data=site+'spatial/nature.json',nature_lab=site+'spatial/nature.html',satellites=site+'review/sensors.json',waveforms=site+'review/waveforms.json')
import precompute
precompute.publish(site)
extra['spatial_summary']=site+'spatial/summary.txt'
extra['spatial_lab']=site+'spatial/lab.html'
extra['independent_observations']=site+'review/independent.json'
import light
topic_buttons='<p><a href="spatial/explore.html">自選全球範圍與圖層</a>　<a href="spatial/nature.html">比較地形、河川、氣候與土壤</a>　<a href="spatial/lab.html">用 Python 畫地震與火山地圖</a>　<a href="spatial/index.html">組合地形、氣候、河川與地震</a>　<a href="review/catalog.csv">查核清單</a></p><p><a href="inquiry/index.html">從地理問題找資料與查證方法</a></p>'+short_topics+'<details><summary>原有主題長清單</summary>'+light.publish(D,groups,site,dump)+'</details>'
extra["light"]=site+"lite/index.json"
import stat_catalog, digest
stat_links=stat_catalog.publish(R,site,dump)
import core_index, plain_tables
core_index.publish()
extra['teaching_topics']=site+'guide/topics.json'
extra['verification_scope']=site+'guide/quality.json'
extra['gis']=site+'gis/start.txt'
extra['rank']=site+'rank/index.json'
extra['coordinate_guide']=site+'geo/coordinates.json'
extra['core']=site+'core/guide.json'
extra['stat_maps']=site+'api/stat-maps.json'
extra["tables_html"]=site+"tables/index.html"
extra["tables_index"]=site+"tables/index.json"
extra["comparisons"]=site+"comparedata/index.json"
extra["reading"]=site+"read.html"
extra["reading_index"]=site+"read/index.json"
extra["outline_compose"]=site+"outlines/compose.txt"
extra["shelf"]=site+"shelf/index.json"
extra["outline_atlas"]=site+"outlines/index.json"
extra["blank_maps"]=site+"studio/index.html"
extra["studio"]=site+"studio.html"
extra["blank_regions"]=site+"workshop/regions.json"
extra["ready_text"]=site+"ready.txt"
extra['investigate']=site+'investigate/start.txt'
extra['investigate_index']=site+'investigate/index.json'
extra['ready']=site+'api/ready.json'
import discovery
featured=discovery.publish(D,groups,site,dump)
extra['crops']=site+'api/crops.json'
extra['agriculture']=site+'api/agriculture.json'
extra['discovery']=site+'api/discovery.json'
extra['maps']=site+'api/maps.json'
extra['start']=site+'START.md'
extra['lessons']=site+'api/lessons.json'
extra['curriculum']=site+'api/curriculum.json'
extra['direct_maps']=site+'shelf/find.html'
extra['quick_topics']=site+'quick/index.json'
extra['chart_selection']=site+'quick/start.txt'
extra['figures']=site+'gallery/start.txt'
extra['nature_transects']=site+'nature46/index.json'
extra['paired_climate']=site+'atlas45/index.json'
extra['lesson_html']=site+'lessons/'
extra['lesson_by_card']=site+'api/by-card.json'
idx=dict(external_source_policy=POLICY,**{k:v for k,v in idx.items() if k!="external_source_policy"})
idx.update(resources=extra,scope=f'{len(D)} 筆來源線索，{len(S)} 份 CSV 快照，1 組連線取值。count 是歷史原始索引，browse_count 是教師主題導覽。',snapshots=['samples/'+k+'.csv' for k in S],guide=site+'api/guide.json',all_charts=site+'api/charts.json',chart_count=len(R))
P('index.json').write_text(json.dumps(idx,ensure_ascii=False,indent=2)+'\n')
# Render a lightweight world preview from the same joined observations
world=json.loads(P('geo/world.json').read_text())
values={r[1]:float(r[3]) for r in S['C02']}
assert len(values)==217 and set(values)-{f[0] for f in world}=={'XKX','GIB','CHI'}
preview=chart.cartography(world,values,'fixed',world=True)[0].split('<rect')[0]
P('world.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="15 75 970 515">'+preview+'</svg>')
logo=P('logo.svg').read_text().strip()
urls=[]
import reading, comparison_pack, fast_values, text_atlas
comparison_pack.publish()
inline_values=fast_values.publish()
reading.publish(D,groups,S,urls,inline_values)
def page(path,title,body,desc='查找地理資料、核對原始來源，免費使用瀏覽器 Python 畫圖。'):
 depth='../' if '/' in path else ''
 urls.append(site+('' if path=='index.html' else path))
 html=f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="author" content="HgeoH"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}｜地理教學 AI</title><meta name="description" content="{esc(desc)}"><link rel="icon" href="{depth}logo.svg" type="image/svg+xml"><link rel="canonical" href="{urls[-1]}"><link rel="stylesheet" href="{depth}style.css"><header><nav><a class="brand" href="{depth}./">{logo}GeoTeachAI <small>地理教學 AI</small></a><div class="actions"><a href="{depth}curriculum.html">依課綱找</a><a href="{depth}directory.html">找資料</a><a href="{depth}charts.html">畫圖</a><a href="/GeoTeachAI/?custom=1">自備資料</a><a href="{depth}ai.html">AI 入口</a><a href="{depth}handoff.html">交給我的 AI</a><a href="https://forms.gle/mjpzQpvxg2ZSvfqYA" rel="noreferrer">回報問題</a></div></nav></header><main>{body}</main><footer>GeoTeachAI　·　作者 HgeoH　·　<a href="{depth}ai.html">程式與 AI 入口</a>　·　<a href="https://github.com/hch-stack/GeoTeachAI">GitHub 共同維護</a>　·　<a href="{depth}participate.html?type=suggest">推薦資料</a><p>資料以原發布機關為準。請核對時間、單位與授權，勿將空間相關當成因果。</p></footer><script defer src="{depth}browse.js"></script></html>'''
 if path=='index.html':
  import home_previews
  home_previews.publish()
  html=html.split('<header>',1)[0]+body+'</html>'
 P(path).write_text(html)
def badge(k):
 return {'csv':'可下載 · 可畫圖','live':'連線畫圖','source':'來源連結'}[D[k]['access']]
def listing(keys,prefix=''):
 out=[]
 for k in keys:
  i=D[k];text=i['title'];key=group(k)
  if k.startswith('CL') and k in S:text+=' · '+'、'.join(dict.fromkeys(r[0] for r in S[k]))
  if k in ['C08','C41','C42']:text='臺灣｜'+text+' · '+i['period']
  if k in evidence:text+=' · '+i['period']
  if k in verified:text+=(' · '+'、'.join(dict.fromkeys(r[0] for r in S[k])) if k.startswith('RG') or k=='C68' else ' · 世界各經濟體')
  if k=='C02':text='世界各經濟體｜65 歲以上人口占比（高齡人口）'
  if k=='C08':text='臺灣 22 縣市及 368 鄉鎮市區｜2025 年底總人口與高齡人口'
  out.append(f'<li data-topic="{key}" data-keywords="{esc(groups[key])} {esc(i.get("period",""))} {"臺灣 高齡人口 人口老化 鄉鎮市區" if k=="C08" else "世界 各國 人口老化 高齡人口" if k=="C02" else "臺中市 老化 高齡" if k=="C49" else ""}" data-kind="{i["access"]}"><small>{k}</small>'+link(prefix+'data/'+k+'.html',text)+f'<span class="tag {"soft" if k not in routes else ""}">{badge(k)}</span></li>')
 return '<ul class="listing">'+''.join(out)+'</ul>'
tiles=''
for j,(slug,title) in enumerate(groups.items(),1):
 keys=[k for k in D if group(k)==slug];cnt=sum(k in routes for k in keys)
 tiles+=f'<a class="card topic" href="topics/{slug}.html"><strong>{j:02}</strong><div><b>{title}</b><small>{len(keys)} 張 · {cnt} 張可畫圖</small></div>↗</a>'
 page('topics/'+slug+'.html',title,'<a class="trail" href="../directory.html">全部主題</a><h1>'+title+f'</h1><p>{len(keys)} 張資料卡 · {cnt} 張可畫圖</p>'+listing(sorted(keys,key=lambda k:k not in routes),'../'))
def options(values):
 return ''.join(f'<option value="{k}">{v}</option>' for k,v in values.items())
filters='<div class="filters"><label>地名、主題或編號<input id="search" type="search" placeholder="例如 高齡、氣候或 C49"></label><label>主題<select id="topic"><option value="">全部主題</option>'+options(groups)+'</select></label><label>用途<select id="kind"><option value="">全部用途</option>'+options({'chart':'可以畫圖','csv':'有 CSV','source':'僅來源','live':'連線取值'})+'</select></label></div><output id="count" aria-live="polite"></output>'
import crops
page('crops.html','臺灣農業核心資料庫',crops.publish(D,S,R,site,dump))
import agriculture
page('agriculture.html','臺灣農業資料',agriculture.publish(D,site,dump))
body='<h1>外部地理資料來源</h1><p>先選主題，再看每一筆能取得什麼。本站抽查過入口；各站可能限量、改版或要求登入。使用前請核對原站授權。</p><p>'+link('api/discovery.json','AI 分頁目錄')+'　'+link('directory.html','全部資料卡')+'</p>'
for slug,label in groups.items():
 entries=[d for d in featured if d['topic']==slug]
 if not entries: continue
 body+='<details class="panel"><summary>'+esc(label)+' · '+str(len(entries))+' 筆</summary>'
 for d in entries:
  body+='<p><span class="tag">'+discovery.LABELS[d['kind']]+'</span> '+link('data/'+d['id']+'.html',esc(d['title']))+'<br>'+esc(d['provider'])+' · '+esc(d['limit'])+'</p>'
 body+='</details>'
page('external.html','外部地理資料來源',body)
# Supplemental search data for teachers. The original machine-readable indexes are unchanged.
core_catalog = json.loads(P('core/index.json').read_text())
plot_ids = {card['id'] for batch in core_catalog['batches']
            for card in json.loads(P(batch['url'].removeprefix(site)).read_text()) if card['charts']}
import wdi49
plot_ids.update(wdi49.EXTRA)
search_rows = [[key,group,theme,title,extra,key in plot_ids,text_atlas.ALIASES.get(key,'')]
               for key,_,group,theme,title,extra in json.loads(P('core/search.json').read_text())]
import wdi47
wdi47.localize(search_rows)
dump('find-core.json',dict(groups=core_catalog['groups'],rows=search_rows,nonmaps=sorted(wdi49.NONMAP),towns=[[t['name'],t['code']] for t in json.loads(P('comparedata/index.json').read_text())['towns']],maps=[k for k,v in routes.items() if set(v)&{'map','symbol','points','coordinates'}]))
page('directory.html','地理資料總目錄',f'<h1>找地理資料</h1><p class="find-links"><a href="quick/catalog.html">跨主題速查</a><a href="external.html">外部來源</a><a href="agriculture.html">臺灣農業</a><a href="core.html">核心資料庫</a><a href="tables/index.html">數值表</a><noscript>下方列出原目錄 {len(D):,} 張資料卡，請使用瀏覽器的尋找功能。</noscript></p>'+filters+listing(D))
page('charts.html','可製圖資料','<h1>選一份資料畫圖</h1><p><a class="btn" href="studio.html">地理製圖工坊</a>　選擇底圖、資料和圖層，下載地圖。</p><p><a href="core.html">核心資料庫製圖 · 世界指標、地形剖面、測站氣溫與臺灣鄉鎮</a></p><p><a href="compare.html">跨年比較</a>　<a href="atlas.html">界線與圖磚</a>　393 份固定資料及 1 份官方連線資料。先選資料卡，再選年份與圖表。或直接選擇<a href="stats.html">統計地圖</a>。也能<a href="?custom=1" onclick="return true">自備資料</a>。</p>'.replace('?custom','./?custom')+'<div class="actions">'+link(routes['C02']['map'],'世界高齡地圖')+' · '+link(routes['C08']['map'],'臺灣縣市圖')+' · '+link(routes['C49']['map'],'臺中市各區圖')+'</div><br>'+filters+listing(routes))
from syllabus import generate
reverse=generate(D,site,page,link,dump)
for k,i in D.items():
 links=[r for r in R if r['params']['id']==k]
 title=i['title'];desc=title+' · '+badge(k)
 body=f'<article class="narrow"><a class="trail" href="../topics/{group(k)}.html">← {groups[group(k)]}　/　{k}</a><h1>{esc(title)}</h1><span class="tag">{badge(k)}</span>　{esc(i.get("period","請至原站核對日期及範圍"))}'
 body+='<p>'+link('../participate.html?id='+k,'這張資料有問題？回報更正')+'</p>'
 if k in reverse:body+='<details><summary>對應課綱學習內容</summary>'+''.join('<p>'+link('../curriculum.html#'+code,code+' '+content)+'</p>' for code,content in reverse[k])+'</details>'
 msg=[k+' '+title,*i['links']]
 if links:
  msg.append('純文字資料與圖表 '+site+'lite/'+k+'.txt')
  msg.append('Python 資料包 '+i['ready'])
  body+='<section class="panel"><h2>貼給 AI 畫圖</h2><p>複製網址，貼上後說明想畫什麼。若 AI 讀不到，請下載後上傳。</p><span hidden id="readyURL">'+i['ready']+'</span><span hidden id="liteURL">'+site+'lite/'+k+'.txt</span><button data-copy="liteURL">複製純文字網址</button>　<button data-copy="readyURL">複製資料包網址</button>　<a download href="../api/ready/'+k+'.json">'+('下載含界線資料包' if any(r['geo'] for r in links) else '下載統計資料包' if k in S else '下載連線指引（需另取數值）')+'</a></section>'
 if 'provider' in i:
  note=i['provider']+' · '+discovery.LABELS[i['kind']]+' · 入口抽查 '+i['checked']
  msg.extend([note,i['limit'],i['terms']])
  body+='<p>'+esc(note)+'</p><p>'+esc(i['terms'])+'</p>'
 if k.startswith('AG'):
  body+='<p>'+link('../agriculture.html','臺灣農業資料與查詢注意事項')+'</p>'
  msg.append('臺灣農業 '+extra['agriculture'])
 if 'example' in i:
  ex=i['example']
  body+='<p>試查 '+esc(ex['label'])+'　'+link(i['links'][0],'開啟農情查詢')+'</p>'
  msg.append('僅在題意相符時使用實測表單範例，核對原表欄位，取不到請老師下載。'+json.dumps(ex,ensure_ascii=False))
  if k in ('AG311','AG312','AG314','AG315','AG316'):
   body+='<p>'+agriculture.WARNING+'</p>'
   msg.append(agriculture.WARNING)
 if 'crop' in i:
  body+='<p><a href="../crops.html">下載含界線資料包與查核紀錄</a></p>'
  msg.append('含界線 '+site+'api/crops-'+i['crop']['scale']+'.json')
 if k=='R3901':
  msg.append('第二網址是同一機構 SIDRA。第一列為欄名，以 D1C 去重，取 V 加總 27 個單位，州排名排除 53。')
  msg.extend(['原站無法讀取時，可加總五組小計，註明未逐筆讀取。',extra['brazil_summary'],'既有 Python 圖，非本次執行 '+site+'R3901.svg'])
  body+='<p>原站暫時無法連線？可用已核對版本的 '+link('../api/R3901-summary.json','五組人口小計')+' 或 '+link('../R3901.svg','查看前五州長條圖')+'　<a download href="../R3901-bw.svg">下載黑白版 SVG</a>'+'。小計含聯邦區，州排名不含聯邦區。</p>'
 if k in evidence:
  msg.append('核對原檔 '+evidence[k]['url'])
  body+='<p>'+link(evidence[k]['url'],'核對原始資料檔')+' · '+esc(i['period'])+'</p>'
 if k in verified:
  msg.append('逐值比對 World Bank WDI · '+verified[k]['version']+' · '+site+'api/verified.json')
  if k.startswith('RG'):msg.append('折線與散布圖可在原網址加 &from=起年&to=迄年，限 meta.years 內兩個遞增年份。')
 if k in S:
  body+='<p>'+link('../handoff.html?table='+k,'帶入這份表格，交給我的 AI')+'　'+link('../api/tables/'+k+'.json','讀取完整資料包')+'</p>'
  msg.append('含欄名、數值與圖表設定 '+site+'api/tables/'+k+'.json')
  msg.extend([i['period']+' · '+i['unit'],i['csv'],restrictions(k,i['limit'])])
  if len(S[k])<=30:msg.append('\n'.join(' | '.join(r) for r in [i['fields'],*S[k]]))
 if k=='C02':msg.append('世界銀行 SP.POP.65UP.TO.ZS · 217 個經濟體，214 筆配對，CHI、GIB、XKX 未上圖。')
 if k in ['C49','C08','C41','C42']:msg.append('高齡人口比例＝同區同月底 65 歲以上人口合計 ÷ 戶籍總人口合計 × 100%。不得平均村里比率。')
 if links:
  body+='<section class="panel"><h2>用瀏覽器畫圖</h2>'
  if k=='C49':
   entry=next(r for r in links if r['params']['chart']=='map')
   rendered=chart.render(entry,'',json.loads(P('districts.json').read_text()),S[k])
   P('C49.svg').write_text(json.loads(rendered)[0])
   body+='<p>'+link('../C49.svg','直接查看地圖與 29 區比例排序（SVG）')+'　<a download href="../C49-bw.svg">下載黑白版 SVG</a>'+'。同色可能有不同數值，請看圖下的百分比。</p>'
   msg.append('靜態地圖與排序 '+site+'C49.svg')
  if k=='C08':body+='<p>'+link(links[4]['url'],'全臺 368 鄉鎮市區 · 固定級距')+'　也可開圖後再選縣市。</p>'
  msg.append('若無法執行 Python，請提供符合條件的完整網址。若未列出，請勿猜測。')
  for j,r in enumerate(links):
   if j==4:body+='<details><summary>更多地區與設定</summary>'
   name=r['title']+' · '+charts[r['params']['chart']]
   body+='<p>'+link(r['url'],name)+'</p>'
   if j<4 or (k=='C08' and r['params'].get('method')=='fixed'):msg.append(name+' '+r['url'])
  if len(links)>4:body+='</details>';msg.append(i['charts'])
  if k in S:body+=f'<a class="btn" href="../samples/{k}.csv" download>下載 CSV · {len(S[k])} 筆</a>'
  body+='</section>'
 msg.append('請核對時間、地區、單位與授權，說明使用限制。來源網址不代表已取得原件。請勿猜數字或宣稱未執行的操作。')
 status,advice,layers=review_info[k]
 msg.append('來源查證 · '+status+' '+advice+' '+site+'review/'+k+'.json')
 body+='<details><summary>如何查證？ '+esc(status)+'</summary><p>'+esc(advice)+'</p><a href="../review/'+k+'.json">查看查證紀錄</a></details>'
 if layers:
  msg.append('可搭配圖層 '+'、'.join(layers)+' '+site+'spatial/README.txt')
  body+='<p><a href="../spatial/index.html">空間分析 · '+esc('、'.join(layers))+'</a></p>'
 if k in stat_links:body+='<p><a class="btn" href="'+stat_links[k]+'">開啟統計地圖</a></p>'
 P('cards/'+k+'.txt').write_text('\n'.join(msg)+'\n')
 body+='<section class="panel"><h2>來源與使用方式</h2><p>'+esc(i.get('limit','請開啟原站確認資料定義及可否下載或轉載。'))+'</p><ol>'+''.join('<li>'+link(u,u)+'</li>' for u in i['links'])+'</ol>'
 if k in S:body+='<p>'+esc(i['terms'])+'</p><small>'+esc(rows_credit:=list(csv.reader(open('samples/'+k+'.csv',encoding='utf-8-sig')))[1][-1])+'</small>'
 body+='<p><button data-copy="msg">複製給 AI</button>　'+link('../cards/'+k+'.txt','純文字')+'</p><details><summary>查看要貼給 AI 的內容</summary><pre id="msg">'+esc('\n'.join(msg))+'</pre></details></section>'
 if k in S:
  body+='<h2>資料內容 · '+esc(i['unit'])+'</h2><div class="table"><table><thead><tr>'+''.join('<th>'+esc(v)+'</th>' for v in i['fields'])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>' for row in S[k])+'</tbody></table></div>'
 if k in S:
  schema={'@context':'https://schema.org','@type':'Dataset','name':title+' · '+k,'url':i['url'],'description':title+'。'+i['period']+'。'+i['unit']+'。'+i['limit'],'isBasedOn':i['links'][0],'variableMeasured':i['fields'],'distribution':{'@type':'DataDownload','contentUrl':i['csv'],'encodingFormat':'text/csv'}}
  if k in verified:schema['license']='https://creativecommons.org/licenses/by/4.0/'
  body+='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('<',r'\u003c')+'</script>'
  desc=title+' · '+i['period']+' · '+i['unit']+' · CSV 與 Python 製圖'
 if restrictions(k,''):body=body.replace('</h1>','</h1><p>'+esc(restrictions(k,''))+'</p>',1)
 if k=='C08':body=body.replace('</h1>','</h1>'+digest.city_counts(),1)
 if '剖面' in title:body=body.replace('</h1>','</h1>'+digest.route_help(),1)
 page('data/'+k+'.html',title+' · '+k,body+'</article>',desc)
page('participate.html','推薦資料與回報錯誤',P('participate.part').read_text())
levels=''.join('<label><input type="radio" name="stage" value="'+level+'"'+(' checked' if level=='不指定' else '')+'>'+level+'</label>' for level in ['國小','國中','高中','不指定'])
options=''
maps=json.loads(P('api/maps.json').read_text())['maps']
for region,label in [('districts','臺中市'),('county','臺灣縣市'),('town','臺灣鄉鎮市區'),('world','世界')]:
 options+='<optgroup label="'+label+'">'
 for m in maps:
  if m['geo']==region:
   options+=f'<option data-card="{m["id"]}" value="{esc(m["packet"].removeprefix(site))}">{m["id"]} · {esc(m["title"])}</option>'
 options+='</optgroup>'
for topic,label in groups.items():
 keys=[k for k in S if D[k]['topic']==topic]
 if keys:
  options+='<optgroup label="完整表格 · '+esc(label)+'">'
  for k in keys:
   options+=f'<option data-card="{k}" value="api/tables/{k}.json">{k} · {esc(D[k]["title"])}</option>'
  options+='</optgroup>'
page('handoff.html','交給我的 AI',P('handoff.part').read_text().replace('@@POLICY@@',POLICY).replace('@@TOPICS@@',topic_buttons).replace('@@LEVELS@@',levels).replace('@@MAPS@@',options))
for extension in ['md','txt']:
 P('GeoTeachAI.'+extension).write_bytes(P('START.md').read_bytes())
def age_maps():
 # Keep links in the static homepage so readers without JavaScript can distinguish scales.
 parts=['<details><summary>臺灣高齡人口比例｜依年份和行政區選地圖</summary>',
        '<p>以同年底 65 歲以上戶籍人口除以總戶籍人口。請依題目選擇縣市、鄉鎮市區或單一城市的各區，不能互相代替。</p><ul>']
 for card in ('C49','C08','C42','C41'):
  packet=json.loads(P(f'api/tables/{card}.json').read_text())
  maps=[]
  for item in packet['routes']:
   opts=item['params']
   if opts['chart']!='map' or opts.get('method','fixed')!='fixed' or opts.get('scale') not in (None,'county','town'): continue
   if opts.get('county'): continue
   maps.append(link(item['url'],item['title']))
  assert maps,card
  parts.append('<li>'+link(f'data/{card}.html',card+' 原表')+' · '+link(packet['source'][0],'戶政司來源')+'<br>'+'<br>'.join(maps)+'</li>')
 return ''.join(parts)+'</ul></details>'
import match_index, map_finder, quick_maps, gis_catalog
extra["questions"]=site+"explore/topics.json"
extra["digest"]=digest.START
extra["map_finder"]=map_finder.GUIDE
extra['matching']=site+'match/index.txt'
import explore
# Keep the full static catalogues available without adding them to every chart request.
def lookup_page(path,title,body):
 urls.append(site+path)
 P(path).write_text(f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}｜GeoTeachAI</title><link rel="canonical" href="{site+path}">
<link rel="stylesheet" href="style.css">
<header><nav><a class="brand" href="./">GeoTeachAI</a><div class="actions"><a href="maps/">統計地圖</a><a href="read.html">查原值</a><a href="handoff.html">交給我的 AI</a></div></nav></header>
<main class="narrow lookup"><h1>{esc(title)}</h1>{body}</main></html>''')

lookup_page('match.html','全站製圖索引',
            '<p>'+link('match/index.txt','依主題分頁的純文字目錄')+'</p>'+match_index.publish(site,groups))
lookup_page('map-finder.html','地圖範圍與圖層',map_finder.publish()+gis_catalog.compact())
lookup_page('observations.html','人口、降水與主題數值',text_atlas.entry()+inline_values+plain_tables.overview())
plot_links=(P('plot-links.part').read_text()
            .replace('@@QUICK_MAPS@@',quick_maps.publish())
            .replace('@@BRIDGES@@',digest.route_help()+digest.city_counts())
            .replace('@@DIGEST@@',digest.home()))
home='<link rel="alternate" type="text/plain" title="AI 全庫選圖" href="https://hch-stack.github.io/GeoTeachAI/quick/start.txt"><link rel="alternate" type="text/html" title="AI 查證與製圖" href="https://hch-stack.github.io/GeoTeachAI/official/start.html"><link rel="alternate" type="application/json" title="AI 官方統計製圖" href="https://hch-stack.github.io/GeoTeachAI/official/finder.json">'
home+= (P('home.part').read_text().replace('@@AGE_MAPS@@',age_maps())
        .replace('@@TOTAL@@',f'{len(D):,}').replace('@@SOURCES@@',f'{len(D)-len(S)-1:,}')
        .replace('@@SIDRA@@',D['R3901']['links'][1]))
for code,value in [('WORLD',routes['C02']['map']),('TW',routes['C08']['map']),('CL',routes['CL01']['climate']),('EQ',routes['EQ01']['points']),('IBGE',D['R3901']['links'][0])]:home=home.replace('@@'+code+'@@',esc(value))
page('index.html','GeoTeachAI 全球地理資料庫',home.replace('@@TOPICS@@',tiles).replace('@@POLICY@@',POLICY),'地理資料與製圖。站內不足請外查官方原表，先查證討論再製圖。')
msg=[f'GeoTeachAI · 原目錄 {len(D):,} 張，另含核心資料。','單頁摘要 '+site+'quick.html','先讀 '+site+'index.json','程式取用 '+site+'api/guide.json','全部指定製圖網址 '+site+'api/charts.json','請區分來源連結、固定快照和原站即時查詢。只回傳清單內符合需求的網址，RG 折線與散布圖可依 api/options.json 加上起迄年，不能推測年份、數值或宣稱已執行。']
msg.insert(1,'Python 製圖優先讀 '+extra['ready'])
msg.insert(1,'2025 臺灣作物含界線 '+extra['crops'])
msg.insert(1,'臺灣農業與農情查詢 '+extra['agriculture'])
msg.insert(1,'AI 分頁來源目錄 '+extra['discovery'])
msg.insert(1,'完整表格資料包 '+extra['tables'])
msg.insert(1,'地圖資料包 '+extra['maps'])
msg.insert(1,'AI 快速指引 '+site+'START.md')
body='<div class="narrow"><h1>AI 與程式資料入口</h1><details><summary>資料不足時如何查證？</summary><p>'+POLICY+'</p></details><p><a href="quick/start.txt">全庫選圖指引</a> · <a href="quick/catalog.html">依主題查原值與來源</a> · '+link('gallery/start.txt','現成圖庫 TXT')+'</p><p><a href="studio/">地理製圖工坊 · AI 速查</a></p><p><a href="core/guide.json">核心資料庫短目錄</a></p><p><a class="btn" href="read.html">從問題找資料</a>　<a href="read/index.json">分層目錄</a></p><p><a href="spatial/index.html">空間分析資料包</a>　<a href="review/index.json">來源查證</a></p><p><a href="inquiry/index.html">地理探究</a>　<a href="inquiry/index.json">查證與跨年查詢目錄</a></p><p><a href="ready.txt">純文字入口</a>　<a href="investigate/start.txt">跨資料查證</a>　<a href="investigate/index.json">合併檔目錄</a>　<a href="lite/index.json">11 類文字目錄</a>　<a download href="draw.py">精簡製圖程式</a> ＋ <a download href="chart.py">製圖模組</a></p><p><a href="api/ready.json">Python 製圖入口</a>　<a href="geoteach.py" download>下載 Python 製圖程式</a></p><p><a href="handoff.html">教師請用「交給我的 AI」</a>　<a href="START.md">AI 快速指引</a>　<a href="api/discovery.json">AI 分頁來源目錄</a>　<a href="api/agriculture.json">臺灣農業</a>　<a href="api/tables.json">完整表格資料包</a>　<a href="api/maps.json">地圖資料包</a></p><p>'+msg[0]+'以下各層可直接讀取，不需執行 JavaScript。</p><button data-copy="ai">複製入口說明</button><pre id="ai">'+esc('\n'.join(msg))+'</pre>'
compare=['GeoTeachAI 高齡人口跨尺度查詢。請使用以下公開摘要，附完整網址與卡號。請分清貼入內容及你親自查證的資料，無法查證請說明。','指標為 65 歲以上人口占總人口的百分比。臺灣為戶籍人口，世界為各經濟體人口估計。各圖年份、定義與級距可能不同，不能只比較顏色。']
for code,kind in [('C49',''),('C08','town'),('C08','county'),('C02','')]:
 row=next(i for i in R if i['params']['id']==code and i['params']['chart']=='map' and i['params'].get('scale','')==kind)
 compare.extend([code+' '+row['title'],{'C49':'臺中 29 區。界線為 2025 年 10 月底，人口為 12 月底。分界 15、18、21、24%。','C08':'全臺 368 區或 22 縣市，先加總人數再算比例。分界 10、15、20、25%。界線 2025 年 10 月底。','C02':'世界銀行 217 個經濟體，214 筆配對，CHI、GIB、XKX 僅列原表。分界 10、15、20、25%。灰色不等於零。'}[code],D[code]['links'][0],row['url']])
body+='<p>'+link(D['C49']['static_map'],'C49 靜態地圖與 29 區比例排序')+'</p>'
body+='<section class="panel"><h2>AI 讀不到網頁時</h2><p>以高齡人口為例，複製四張圖的來源、年份、分級和完整網址，貼到 AI 再提問。其他主題請從個別資料卡複製。</p><button data-copy="compare">複製高齡人口比較資料</button><details><summary>查看摘要與連結</summary><pre id="compare">'+esc('\n'.join(compare))+'</pre></details></section>'
body+='<p>'+link('api/curriculum.json','依課綱學習內容查詢資料來源')+'</p>'
body+='<p>'+link('api/lessons.json','用課綱代碼找單條資料')+'　比對 code 或 alias，再讀取 url 的資料、限制和製圖選項。</p>'
msg.append('按課綱代碼查詢 '+site+'api/lessons.json')
msg.append('課綱對照 '+site+'api/curriculum.json')
body+='<h2>第一層 · 選主題</h2><p>'+link('index.json','index.json')+'　'+link('api/guide.json','取用規則')+'　'+link('api/cards.json','完整資料卡')+'　'+link('catalog.csv','CSV 目錄')+'</p><ul>'
for t in idx['topics']:body+='<li>'+link(t['browse_list'],t['topic']+' · '+str(t['browse_count']))+'　'+link(t['browse_page'],'網頁版')+'</li>'
body+='</ul><h2>第二層 · 查原始來源與限制</h2><p>卡片內 access 為 source 時請回原站，csv 可取固定快照，live 須連網。無法取值請說明。</p>'
for k in ['C02','C08','C49','R3901','N36C','N36D','N36F','M-08']:
 d=D[k];body+='<p>'+link(d['url'],k+' '+d['title'])+'<br>'+link(d['links'][0],d['links'][0])+'</p>'
 msg.append(k+' '+d['title']+' '+d['links'][0]+' '+d['url'])
body+='<h2>第三層 · 選製圖連結</h2><p><a href="api/stat-maps.json">四種統計地圖與各洲製圖網址</a></p><p>'+link('api/charts.json','全部 '+str(len(R))+' 組選項與完整網址')+'　'+link('routes.json','常用預設')+'</p><p>確認卡號、年份、尺度、指標、圖種與分級法。沒有完全相符的組合請追問。程式在教師開啟連結後於瀏覽器執行。</p>'
for k in ['C02','C08','C49','R3901','CL01','EQ01']:
 for r in [r for r in R if r['params']['id']==k][:5]:
  body+='<p>'+esc(k+' '+r['title'])+'<br>'+link(r['url'],r['url'])+'</p>';msg.append(r['title']+' '+r['url'])
exec(P('atlas_pages.py').read_text(),globals().copy())
body+='<p>'+link('quick.html','單頁摘要 · AI 無法逐層讀取時使用')+'</p>'
body+='<h2>第四層 · 空間資料與查證</h2><p>'+link('atlas.html','世界界線及地圖服務')+'　'+link('compare.html','跨年與跨來源比較')+'</p><p>'+link('api/options.json','可調年份規則')+'　'+link('api/regions.json','向量界線')+'　'+link('api/wmts.json','圖磚服務')+'　'+link('api/verified.json','原站查核網址')+'</p>'
msg.extend([site+'compare.html',site+'atlas.html',site+'api/options.json'])
page('ai.html','AI 與程式入口',body+'</div>')
msg.insert(1,'統計地圖：依卡號開啟 links，核對範圍與單位後直接提供 url '+site+'api/stat-maps.json')
msg.insert(1,'世界指標、各國、鄉鎮、測站、地形剖面 '+site+'core/guide.json')
msg.insert(1,'完整靜態表 '+site+'tables/index.html 主題數值 '+site+'tables/summary.json 跨年與跨區 '+site+'comparedata/index.html')
msg.insert(1,'跨主題合併表 '+site+'read.html')
msg.insert(1,'鄉鎮高齡與測站降水 '+site+'quickdata/index.json')
msg.insert(1,'按問題查數值、出處與製圖網址 '+site+'answers/index.txt')
msg.insert(1,'依提問選資料 '+site+'explore/ 常用說法 '+site+'explore/topics.json')
msg.insert(1,'全庫輕量版 '+digest.START)
msg.insert(1,'統計地圖與數值 '+quick_maps.START)
urls.extend(site+p.as_posix() for p in sorted(P('maps').glob('*.html')))
msg.append('現成圖庫與課綱 '+site+'gallery/start.txt')
msg.insert(1,'全庫選圖與查證 '+site+'quick/start.txt')
msg.insert(1,'站內不足外查官方原表，先查證討論再製圖。')
msg.insert(next(i for i,line in enumerate(msg) if site+'read.html' in line)+1,POLICY)
P('start.txt').write_text('\n'.join(msg)+'\n')
P('llms.txt').write_text('# GeoTeachAI\n\n'+P('start.txt').read_text())
urls.extend(site+p.as_posix() for p in sorted(P('quickdata').glob('*.html')))
urls.extend(plain_tables.publish())
text_atlas.publish()
explore.publish()
lookup_page('plot-links.html','快速選圖',plot_links.replace('@@SHORTCUTS@@',explore.shortcuts()))
urls.extend(site+name for name in ('blank.html','studio.html','studio/index.html','gis/index.html','rank/index.html'))
urls.extend(site+p.as_posix() for p in sorted(P('explore').glob('*.html')))
urls.extend(site+p.as_posix() for p in sorted(P('digest').glob('*.html')))
urls.extend(site+p.as_posix() for p in sorted(P('comparedata').glob('*.html')))
urls.append(site+'shelf/find.html')
P('sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+u+'</loc></url>' for u in urls)+'</urlset>')
print(len(urls),'pages',len(R),'routes')
P('api/guide.json').write_text(json.dumps(dict(external_source_policy=POLICY,resources=extra,start=site+'index.json',topics=idx['topics'],cards=site+'api/cards.json',chart_list=site+'api/charts.json',rules=['課綱代碼可查 resources.lessons 的 code 或 alias，url 與 selection.resources 提供資料，gap 和 cards 說明缺口與對應卡。','topic.file 相對 index.json。先找卡號，access 為 source 僅提供來源，csv 是固定快照，live 須連官方。','本站圖址依 params 對應 url，僅 RG 折線與散布圖可依 options.json 縮短期間。未收錄的組合無法保證站內支援。亦可用原表另行製圖。','沒有執行或讀到原始資料要說明，提供網站連結不等於已製圖。','統計母數、期間、缺值與邊界版本須揭露。不得把相關當成因果。'],chart_types=charts),ensure_ascii=False,indent=2))

from workshop import compose_catalog
compose_catalog.build()
import readme_sync
readme_sync.publish()

# Keep standalone and online print exports on the same Python implementation.
from print_svg import print_svg
for name in ('C49','R3901'):
    P(name+'-bw.svg').write_text(print_svg(P(name+'.svg').read_text()))
print_code=P('print.part').read_text().replace('@@PRINT_PY@@',json.dumps(P('print_svg.py').read_text(),ensure_ascii=False))
P('print.js').write_text(print_code)
standalone=P('GeoTeachAI.html')
before,rest=standalone.read_text().split('/* print-start */')
_,after=rest.split('/* print-end */')
standalone.write_text(before+'/* print-start */'+print_code+'/* print-end */'+after)

import studio_catalog
studio_catalog.publish()
import official_guide
official_guide.publish()
import flow_pack
flow_pack.publish()

import gis_catalog, rank_audit
gis_catalog.publish()
rank_audit.main()

import teaching_guide
teaching_guide.publish()
import farm42, nature42, boundary42
farm42.publish()
nature42.publish()
import nature46
nature46.publish()
boundary42.publish()
import stock41
stock41.publish()
import shelf_catalog
shelf_catalog.publish()
import quick46
quick46.publish()
# First pass builds reverse links and lesson IDs for teaching_guide.
# Refresh evidence labels only after the shelf reflects this build's audit.
if generate(D,site,page,link,dump) != reverse:
    raise ValueError('課綱反向連結在查證資料更新後發生變動')

import figure_library
figure_library.publish()

from standard.publish import publish as publish_standard
publish_standard()
