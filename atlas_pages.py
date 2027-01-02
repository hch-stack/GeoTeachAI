"""Executed in build.py after chart generation."""
regions=json.loads(P('api/regions.json').read_text())
wmts=json.loads(P('api/wmts.json').read_text())
contrast=json.loads(P('api/comparison.json').read_text())
a0,a1=(regions[k]['areas'] for k in ('adm0','adm1'))
body='<h1>界線與地圖服務</h1><p><a href="#areas">各國與第一級行政區</a>　<a href="#layers">圖磚與衛星影像</a>　'+link('data/H36L.html','臺灣歷史地圖')+'</p>'
body+='<h2 id="areas">下載界線</h2><p>'+esc(regions['notice'])+' 下載 GeoJSON 可交給 AI 用 Python 繪製。請用原圖代碼核對，勿直接合併同名地區。</p><p>'+link('api/regions.json','程式目錄')+'　'+link(regions['adm0']['source'],'原始國界')+'　'+link(regions['adm1']['source'],'原始分區')+'　'+link('https://www.naturalearthdata.com/about/terms-of-use/','使用條款')+'</p>'
body+='<label>輸入地名或代碼<input id="lookup" placeholder="例如 Japan 或 BRA"></label><div class="table"><table><thead><tr><th>代碼</th><th>國家或地區</th><th>界線</th><th>第一級分區</th></tr></thead><tbody id="areaslist">'
for code in sorted(set(a0)|set(a1)):
 col=lambda a,label:link(a[code]['url'],label) if code in a else '未收錄'
 body+='<tr><td>'+esc(code)+'</td><td>'+esc(' · '.join(dict.fromkeys(a[code]['name'] for a in [a0,a1] if code in a)))+'</td><td>'+col(a0,'下載')+'</td><td>'+col(a1,str(a1.get(code,{}).get('count'))+' 筆')+'</td></tr>'
body+='</tbody></table></div><script>document.getElementById("lookup").oninput=e=>{for(const row of document.querySelectorAll("#areaslist tr"))row.hidden=!row.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase())}</script>'
body+='<h2 id="layers">線上圖層 · '+str(len(wmts))+' 項</h2><p>從原站查看服務條款。已查到服務清單、圖層與格網名稱。影像需另行連線，請勿大量下載或自行轉載。圖磚不能取代統計值與向量界線。</p><p>'+link('api/wmts.json','WMTS 程式目錄')+'　'+link('https://worldview.earthdata.nasa.gov/','NASA Worldview')+'　'+link('data/G-TH5301.html','Landsat 地表溫度')+'</p>'
for agency in sorted({v['agency'] for v in wmts}):
 group_rows=[i for i in wmts if i['agency']==agency]
 body+='<section class="panel"><h3>'+esc(agency)+'</h3><p>'+link(group_rows[0]['official'],'原站')+'　'+link(group_rows[0]['capabilities'],'機器可讀服務清單')+'</p><ul>'+''.join('<li>'+esc(i['name']+' · '+i['layer']+' · '+i['matrix_set'])+'</li>' for i in group_rows)+'</ul></section>'
page('atlas.html','各國界線、衛星影像與歷史地圖',body)
example=next(r for r in R if r['params']['id']=='RG01' and r['params'].get('country')=='JPN' and r['params'].get('metric')=='SP.POP.65UP.TO.ZS')['url']+'&from=2015&to=2022'
dump('api/options.json',dict(defaults=site+'api/charts.json',example=example,rule='只限 RG 折線與散布圖。在清單原網址附加 from 和 to。兩值必須出現在同一筆 meta.years，且 from < to。其他參數須與原網址完全相符。未列年份不補值。'))
body='<h1>比較世界各地的變化</h1><h2>先選指標</h2><div class="grid">'
for k in ['C102','C05','C75','C31','C110','C29']:
 body+='<a class="card" href="data/'+k+'.html"><b>'+esc(D[k]['title'])+'</b><small>'+esc(D[k]['period'])+' · 地圖與排名</small></a>'
body+='</div><h2>同一地區，不同年份</h2><p>'+link(example,'試畫日本 2015–2022 年高齡人口占比')+'。選擇地區、指標及起迄年。折線遇到缺年會中斷，散布圖每點代表一年。</p><details><summary>展開 105 組區域資料</summary>'+listing(sorted(k for k in verified if k.startswith('RG')))+'</details>'
body+='<h2>同一年，為什麼人口數不同？</h2><section class="panel"><h3>巴西 · 2022 年</h3>'
for j,k in enumerate(['IBGE','WDI']):body+='<p>'+link(contrast['links'][j],k+' 原始資料')+f'　{contrast[k]:,} 人</p>'
body+=f'<p>兩者相差 {contrast["difference"]:,} 人。'+esc(contrast['note'])+'</p><p>'+link('data/R3901.html','查普查資料')+'　'+link('api/comparison.json','比對紀錄')+'　'+link('api/verified.json','世界銀行查核清單')+'</p></section>'
page('compare.html','世界指標、跨年與跨來源比較',body)
quick=[f'GeoTeachAI 地理教學 AI · 11 類共 {len(D):,} 卡，393 份 CSV。完整目錄 '+site+'index.json','本站僅引用下列值。站內不足另查官方原表，分列來源，核實後先討論再製圖。請附卡號與原始來源，說明是否親自讀到原站。無法執行 Python 時提供完整連結。']
for k in ['C02','C08','C49','C31','C75','C110','C05','RG01']:
 d=D[k]
 quick.extend([k+' · '+d['title']+' · '+d['period'],d['links'][0],d['csv']])
 if k=='RG01':
  quick.extend([d['links'][1],'日本 · 65 歲以上人口占比（%）']+[r[2]+' '+r[4] for r in S[k] if r[1]=='JPN']+[example])
 elif k in ('C08','C49'):
  quick.append('65 歲以上戶籍人口合計 ÷ 同期同區總戶籍人口合計 × 100%。勿平均比率。')
  quick.extend([i['title']+' '+i['url'] for i in R if i['params']['id']==k and i['params']['chart']=='map' and not i['params'].get('county') and i['params'].get('method','fixed')=='fixed'])
 else:
  quick.extend([r[0]+' '+r[2]+' '+r[3]+' '+d['unit'] for r in S[k] if r[1] in ['JPN','BRA','KEN']]+[routes[k]['map']])
quick.extend([contrast['note'],*contrast['links']])
P('quick.txt').write_text('\n'.join(quick))
page('quick.html','世界地理指標、臺灣高齡人口與製圖網址','<h1>地理教學 AI · 常用資料摘要</h1><p>先把本頁網址貼給 AI。若讀不到，可改貼下方內容。'+link('quick.txt','純文字')+'</p><button data-copy="brief">複製給 AI</button><pre id="brief">'+esc(P('quick.txt').read_text())+'</pre>')
