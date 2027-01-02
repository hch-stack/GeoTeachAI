const $=id=>document.getElementById(id)
function chartParams(search){
 const args=new URLSearchParams(search)
 for(const key of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'])args.delete(key)
 // Some chat clients encode the separator inside id. Only split one exact
 // id/plot pair. openCard still requires a registered chart on that card.
 const pair=args.size===1 && args.get('id')?.match(/^([A-Za-z0-9_.-]+)&plot=([A-Za-z0-9_.-]+)$/)
 if(pair){
  args.set('id',pair[1])
  args.set('plot',pair[2])
 }
 return args
}
const args=chartParams(location.search)
const names={compare:'同站兩期氣溫比較',climate:'降水與日最高、最低溫',wet_days:'平均雨日數',senior_pct:'高齡人口占比（%）',dependency_ratio:'扶養比（每百人）',age0_14:'0–14 歲人口',age15_64:'15–64 歲人口',age65:'65 歲以上人口',births:'出生登記',deaths:'死亡登記',population:'年底戶籍人口',move_in:'戶籍遷入',move_out:'戶籍遷出',density:'人口密度',name:'地區',code:'代碼',period:'期間',natural_change:'自然增減',net_moves:'淨遷移',original_name:'原名',area_km2:'面積（平方公里）',month:'月份',years_used:'有效年數',mean_C:'平均溫度（°C）',economy:'經濟體代碼'}
async function get(path,mode='json',timeout=30000){
 const resp=await fetch(path,{signal:AbortSignal.timeout(timeout)})
 if(!resp.ok)throw Error('無法讀取資料')
 return resp[mode]()
}
function browse(idx,rows){
 $('message').textContent=''
 $('browse').hidden=false
 for(const [k,v] of Object.entries(idx.groups))$('group').add(new Option(k==='climate'?v+' 1991–2020':v,k))
 $('query').value=args.get('q')||''
 const aliases={'達爾文':'darwin','邁阿密':'miami','東京':'tokyo','日本':'japan','美國':'united states','中國':'china','加拿大':'canada','英國':'united kingdom','澳洲':'australia','印度':'india','肯亞':'kenya','巴西':'brazil','法國':'france','智利':'chile','埃及':'egypt'}
 const norm=x=>x.toLowerCase().replaceAll('台','臺')
 let matched,shown
 function more(){
  for(const [id,,g,t,title] of matched.slice(shown,shown+18)){
   const link=document.createElement('a'),meta=document.createElement('small')
   link.href='?id='+encodeURIComponent(id)
   meta.textContent=idx.groups[g]+(g==='climate'?' 1991–2020':'')+' · '+t+' · '+id
   link.append(meta,title)
   $('list').append(link)
  }
  shown+=18
  $('more').hidden=shown>=matched.length
 }
 function filter(){
  const words=norm($('query').value).trim().split(/\s+/)
  matched=rows.filter(([id,,g,t,title,extra])=>(!$('group').value||g===$('group').value)&&(!$('theme').value||t===$('theme').value)&&words.every(w=>{const text=norm([id,idx.groups[g],t,title,extra].join(' '));return text.includes(w)||(aliases[w]&&text.includes(aliases[w]))}))
  $('matches').textContent=matched.length?'找到 '+matched.length.toLocaleString()+' 張資料卡':'找不到資料，請試試較短的關鍵字或英文站名。'
  $('list').replaceChildren()
  shown=0
  more()
 }
 function themes(){
  $('theme').replaceChildren(new Option('全部',''))
  for(const t of new Set(rows.filter(r=>r[2]===$('group').value).map(r=>r[3])))$('theme').add(new Option(t,t))
  $('theme').disabled=!$('group').value
  filter()
 }
 $('group').onchange=themes
 $('theme').onchange=$('query').oninput=filter
 $('more').onclick=more
 themes()
 get('place-names.json').then(names=>{
  for(const row of rows){
   const [id,,g,t,title]=row
   if(['climate','baseline'].includes(g))row[4]=[names.regions[t],names.stations[id],title].filter(Boolean).join(' · ')
  }
  filter()
 }).catch(()=>{})
}
const sourceGuidance='站內不足或讀取受阻，主動搜尋政府、國際組織或研究機構原表。分列站內外來源與網址，核對年份、範圍、定義及單位，查證後先討論再製圖。替代須說明差異並經同意。無法查證明說，不猜數字。'
async function copy(value){
 try{await navigator.clipboard.writeText(value);$('feedback').textContent='已複製，可以貼上。'}
 catch{$('feedback').textContent=value}
}
async function verified(bytes,hash){
 const sha=await crypto.subtle.digest('SHA-256',bytes)
 if(Array.from(new Uint8Array(sha),n=>n.toString(16).padStart(2,'0')).join('')!==hash)throw Error('版本不符')
 return bytes
}
async function packet(c,batch){
 let mirror
 async function load(ext){
  try{return await verified(await get(c[ext].replace('https://hch-stack.github.io/GeoTeachAI/',''),'arrayBuffer',10000),c.sha256[ext])}
  catch{
   mirror??=get('core/'+batch+'.bin','blob').then(b=>new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).json())
   const value=(await mirror)[c.id+'.'+ext]
   return verified(new TextEncoder().encode(value),c.sha256[ext])
  }
 }
 const [json,csv]=await Promise.all([load('json'),load('csv')])
 if(mirror){
  $('json').download=c.id+'.json'
  $('json').href=URL.createObjectURL(new Blob([json],{type:'application/json'}))
  $('json').textContent='下載同版 JSON 備份'
 }
 $('csv').download=c.id+'.csv'
 $('csv').href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}))
 const data=JSON.parse(new TextDecoder().decode(json))
 if((data.rows||data).length!==c.count)throw Error('筆數不符')
 $('message').textContent=(mirror?'已讀取本站同源備份。':'已讀取本站原檔。')+'已核對檔案與筆數。'
 return data
}
let runtime
async function python(){
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 if(!window.loadPyodide)await new Promise((ok,no)=>{
  const script=document.createElement('script')
  script.src=base+'pyodide.js';script.onload=ok;script.onerror=no;document.head.append(script)
 })
 const py=await window.loadPyodide({indexURL:base})
 for(const f of ['chart.py','stat_plot.py','core_plot.py'])py.runPython(await get(f,'text'))
 return py
}
// Share the displayed data, even when the receiving AI cannot follow links.
function filterWorld(header,rows,places,terms){
 const years=terms.filter(t=>/^\d{4}$/.test(t))
 const names=terms.filter(t=>t&&!years.includes(t))
 const cols=header.split('\t')
 const select=line=>line.split('\t').filter((_,i)=>!i||!years.length||years.includes(cols[i])).join('\t')
 if(years.some(y=>!cols.includes(y)))return [header,[]]
 return [select(header),rows.filter(row=>{
  const code=row.split('\t',1)[0]
  return !names.length||names.includes(code.toLowerCase())||names.includes(places[code])
 }).map(select)]
}
function shareRows(c,table,places){
 const [header,...rows]=Array.from(table.rows,r=>Array.from(r.cells,v=>v.textContent).join('\t'))
 const filter=document.createElement('input')
 filter.type='search'
 filter.placeholder='選填地名、代碼或年份'
 const label=document.createElement('label')
 label.append('只複製含有這些字的列（空格分開，可選多地）',filter)
 if(c.group==='world')filter.placeholder='例如 日本 韓國 2023 或 JPN KOR'
 const status=document.createElement('p')
 status.setAttribute('role','status')
 const box=document.createElement('details')
 const summary=document.createElement('summary')
 summary.textContent='AI 打不開網址？選取要複製的資料'
 box.append(summary,label,status)
 $('feedback').before(box)
 const norm=s=>s.toLowerCase().replaceAll('台','臺')
 let matches,columns=header
 function select(){
  const terms=norm(filter.value).trim().split(/\s+/)
  if(c.group==='world'){[columns,matches]=filterWorld(header,rows,places,terms)}
  else matches=rows.filter(line=>terms.some(term=>norm(line).includes(term)))
  const large=matches.join('\n').length>12000
  status.textContent='符合 '+matches.length+' / '+rows.length+' 筆。'+(large?'請縮小範圍，或下載 CSV 交給 AI。':'按「複製給 AI」即可帶入數值與來源。')
  return matches.length>0&&!large
 }
 filter.oninput=select
 box.open=!select()
 $('copy').onclick=()=>{
  if(!select()){
   box.open=true
   $('feedback').textContent=matches.length?'資料較長，請輸入地名或年份後再複製。':'找不到符合的資料，請換個關鍵字。'
   filter.focus()
   return
  }
  const chart=c.charts[$('metric').value]
  copy(['GeoTeachAI '+c.title,sourceGuidance,$('meta').textContent,c.limit,$('credit').textContent,
   ...new Set([c.source,...(c.sources||[]),c.page,c.html,c.json,c.paired_json]),
   '以下為 '+matches.length+' / '+rows.length+' 筆。'+(matches.length<rows.length?'僅為部分資料，不能推論全體排名。':''),
   columns,...matches,chart&&!filter.value.trim()&&'本站製圖 '+chart,
   '請依上列數值回答，列出計算、單位與來源。缺值不可當零，未讀原站請勿聲稱已獨立查證。'].filter(Boolean).join('\n'))
 }
}
// Use the rendered legend so the mobile key always follows the actual breaks,
// including tied quantiles, county filters and circles of different sizes.
function mapPreview(svg){
 const doc=new DOMParser().parseFromString(svg,'image/svg+xml')
 const legend=$('map-legend'),view=$('map-window'),button=$('map-zoom')
 const title=doc.querySelector('text[data-part="title"]')?.textContent
 if(title)$('figure').alt=title
 const heading=document.createElement('strong')
 heading.textContent=title||'地圖圖例'
 legend.replaceChildren(heading)
 for(const mark of doc.querySelectorAll('rect[data-part="legend"],circle[data-part="legend"]')){
  const label=mark.nextElementSibling
  if(label?.localName!=='text')continue
  const item=document.createElement('span'),chip=document.createElement('i')
  const circle=mark.localName==='circle'
  const width=circle?2*Number(mark.getAttribute('r')):20
  chip.style.width=chip.style.height=width+'px'
  chip.style.backgroundColor=mark.getAttribute('fill')
  if(circle)chip.style.borderRadius='50%'
  chip.setAttribute('aria-hidden','true')
  item.append(chip,label.textContent)
  legend.append(item)
 }
 const symbols=!!doc.querySelector('circle[data-part="legend"]')
 if(symbols){
  const note=document.createElement('small')
  note.textContent='圓的大小表示級別，零值不畫圓。符號可能重疊。'
  legend.append(note)
 }
 function zoom(on){
  view.classList.toggle('zoomed',on)
  view.tabIndex=on?0:-1
  button.setAttribute('aria-pressed',String(on))
  button.textContent=on?'顯示全圖':'放大地圖'
  $('map-hint').hidden=!on
  // Open at the map centre. Graduated-symbol maps use the left two thirds.
  const centre=symbols?1/3:1/2
  view.scrollLeft=on?view.scrollWidth*centre-view.clientWidth/2:0
  view.scrollTop=on?(view.scrollHeight-view.clientHeight)/2:0
 }
 button.onclick=()=>zoom(!view.classList.contains('zoomed'))
 zoom(false)
 $('map-tools').hidden=false
 legend.hidden=legend.childElementCount<2
}
async function openCard(c,batch,translations,places){
 const requested=args.get('plot')
 const county=(args.get('county')||'').replace(/^台/,'臺')
 const local=c&&['annual','ages'].includes(c.group)
 if(args.has('county')&&(!local||!requested||!/^[一-龥]{2}[縣市]$/.test(county)))throw Error('請指定有效縣市、年份與指標。')
 if(c?.group==='world'&&!Object.keys(c.charts).length){
  const menu=await get('quick/draw/'+c.id+'.json')
  if(menu.id!==c.id||menu.sha256!==c.sha256.json||
    Object.entries(menu.routes).some(([key,url])=>url!==c.page+'&plot='+key))
   throw Error('選項與資料版本不一致，請重新載入。')
  c={...c,charts:menu.routes,indicators:menu.labels,preferred:menu.default,
     render49:menu.kind,limit:menu.chart+' · '+menu.limit,title:menu.title,english:c.title.split('｜').at(-1)}
 }
 if(c?.id==='WB-EG.ELC.RNWX.ZS')c={...c,limit:'原表有負值，請核對水力及抽蓄口徑，勿排名。'}
 if(!c||args.size!==(args.has('plot')?2:1)+(county?1:0)||args.has('plot')&&!Object.hasOwn(c.charts,requested))throw Error('不支援這個製圖連結，請重新選擇。')
 const data=await packet(c,batch)
 if(c.group==='world'){
  const z=translations[c.id]
  if(z&&!c.render49&&c.title.endsWith('｜'+z.en)){
   c={...c,title:z.zh,english:z.en,unit:'',limit:[z.note,c.limit].filter(Boolean).join(' ')}
  }
 }
 const rows=county?data.filter(r=>r.name.slice(0,3)===county):data.rows||data
 if(county){
  if(!rows.length)throw Error('查無這個縣市，不以全臺圖替代。')
  c={...c,county,title:c.title.replace('臺灣鄉鎮市區',county+'各鄉鎮市區'),
     charts:Object.fromEntries(Object.entries(c.charts).map(([key,url])=>[key,url+'&county='+encodeURIComponent(county)]))}
 }
 $('entry').hidden=false
 $('title').textContent=document.title=c.title
 $('meta').textContent=[c.id,c.theme,c.period,c.unit,county?county+' '+rows.length+' 筆（下載檔含全臺）':c.count+' 筆',c.lat!=null?'緯度 '+c.lat+'，經度 '+c.lon:''].filter(Boolean).join(' · ')
 $('limit').textContent=c.limit
 $('source').href=c.source
 function companion(url,label){
  const a=document.createElement('a')
  a.href=url
  a.textContent=label
  $('source').after(a)
 }
 if(c.english)companion('quick/'+c.id+'.html',Object.keys(c.charts).length?'查年份與製圖':'查圖表建議與限制')
 if(c.html)companion(c.html.replace('https://hch-stack.github.io/GeoTeachAI/',''),'讀完整靜態表')
 if(c.group==='annual'){
  $('source').textContent='出生、死亡來源 '+c.source.split('/').pop()
  for(const url of c.sources.slice(1))companion(url,url.endsWith('/77144')?'遷移來源':'出生、死亡來源 '+url.split('/').pop())
 }
 if(c.group==='regions')$('source').textContent='世界銀行原始 ZIP（大型檔）'
 if(c.group==='regions')companion('library/data/regions/sources.json','指標定義與彙總方式')
 if(c.paired_page)companion(c.group==='climate'?c.paired_page+'&plot=compare':c.paired_page,'同站氣溫 '+(c.group==='baseline'?'1991–2020':'1961–1990'))
 $('json').href=c.json
 $('csv').hidden=true
 $('copy').onclick=()=>copy(['請使用 GeoTeachAI '+c.title,sourceGuidance,c.page,c.html,c.json,...(c.paired_json?['同站另一期 '+c.paired_json]:[]),'請先核對期間、單位與來源。若無法讀取，請告訴我，不要猜數字。',c.charts[$('metric').value]||''].join('\n'))
 $('csv').hidden=false
 const keys=data.fields||Object.keys(data[0])
 const table=document.createElement('table')
 const tr=table.insertRow()
 const labels=c.comparison?['月份','1961–1990（°C）','1991–2020（°C）','後期減前期（°C）','前期有效年數','後期有效年數']:data.labels||keys
 for(const key of labels){const th=document.createElement('th');th.textContent=names[key]||key;tr.append(th)}
 for(const row of c.comparison?.rows||rows){
  const r=table.insertRow()
  for(const v of Array.isArray(row)?row:keys.map(k=>row[k]))r.insertCell().textContent=v??'缺值'
 }
 $('table').append(table)
 $('credit').textContent=[c.english,c.license,data.credit||c.credit,data.method,data.definition,data.limitations,c.group==='world'?'空白代表缺值。不同年份的資料覆蓋與設色分級會改變。':''].filter(Boolean).join(' · ')
 get('guide/quality.json').then(q=>{
  if(!q.cards[c.id])return
  const a=document.createElement('a')
  a.href='guide/topics.html#quality'
  a.textContent=[q.legend[q.cards[c.id]],q.evidence[c.id]?.date,q.evidence[c.id]?.scope].filter(Boolean).join(' · ')
  $('credit').prepend(a,' · ')
 }).catch(()=>{})
 if(c.economies){const a=document.createElement('a');a.href=c.economies;a.textContent='經濟體代碼與名稱';$('credit').append(' ',a)}
 shareRows(c,table,places)
 $('details').hidden=false
 const options=Object.keys(c.charts)
 if(!options.length){$('details').open=true;return}
 if(['base','local'].includes(c.render49))$('metric').closest('label').firstChild.textContent='選擇經濟體'
 $('controls').hidden=false
 for(const key of options)$('metric').add(new Option(c.indicators?.[key]||names[key]||(key==='line'?'折線圖':key+' 年'),key))
 $('metric').value=requested||c.preferred||(c.group==='world'?options.at(-1):options[0])
 if(local){
  const label=document.createElement('label'),area=document.createElement('select')
  label.textContent='製圖範圍'
  area.add(new Option('全臺',''))
  for(const name of new Set(data.map(r=>r.name.slice(0,3))))area.add(new Option(name,name))
  area.value=county
  area.onchange=()=>{
   const p=new URLSearchParams({id:c.id,plot:$('metric').value})
   if(area.value)p.set('county',area.value)
   location.search=p.toString()
  }
  label.append(area)
  $('controls').prepend(label)
 }
 let ticket=0,blob
 const select=()=>{
  ticket++
  if(blob)URL.revokeObjectURL(blob)
  $('result').hidden=true
  $('draw').disabled=false
  $('message').textContent='已更換選項，請重新製圖。'
  history.replaceState(null,'',new URL(c.charts[$('metric').value]).search)
 }
 $('metric').onchange=select
 $('copylink').onclick=()=>copy(c.charts[$('metric').value])
 $('large').onclick=()=>window.open(blob,'_blank','noopener')
 async function draw(){
  select()
  const version=ticket,metric=$('metric').value
  $('draw').disabled=true
  $('message').textContent='正在瀏覽器執行 Python，首次載入需要一些時間…'
  try{
   const path=['score','signed','local','base'].includes(c.render49)?null:{world:'world',taiwan:'town',annual:'town',ages:'town'}[c.group]
   const [py,geo]=await Promise.all([runtime??=python().catch(e=>{runtime=null;throw e}),path?get('geo/'+path+'.json','text'):''])
   if(version!==ticket)return
   py.globals.set('payload',JSON.stringify([c,data,metric,geo]))
   const [svg,note]=JSON.parse(py.runPython('core_chart(*json.loads(payload))'))
   blob=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}))
   $('figure').alt=c.title
   $('figure').src=$('svg').href=blob
   if(path==='town')mapPreview(svg)
   $('svg').download=c.id+'-'+(county?county+'-':'')+metric+'.svg'
   window.attachPrint?.($('svg'),py,svg)
   $('result').hidden=false
   $('message').textContent=($('json').download?'本站備份已核對。':'')+note
  }catch(e){console.warn(e);if(version===ticket)$('message').textContent='未完成製圖，請核對網路與資料，仍可下載統計表。'}
  finally{if(ticket===version)$('draw').disabled=false}
 }
 $('draw').onclick=draw
 if(requested)await draw()
}
try{
 const needLabels=!args.has('id')||args.get('id').startsWith('WB-')
 const [rows,dict]=await Promise.all([get('core/search.json'),needLabels?get('quick/zh.json','json',8000).catch(()=>({})):{}])
 if(!args.has('id'))for(const row of rows){
  const z=dict[row[0]]
  if(z){
   row[5]+=' '+row[4]+' '+z.keywords
   row[4]=z.zh
  }
 }
 if(!args.has('id')&&!args.has('plot'))browse(await get('core/index.json'),rows)
 else{
  const row=rows.find(r=>r[0]===args.get('id'))
  if(!row)throw Error('資料卡不存在，請回到核心資料庫重新選擇。')
  const cards=await get('core/'+row[1]+'.json')
  const places=Object.fromEntries(rows.filter(r=>r[0].startsWith('REG')&&r[0].length===6).map(r=>[r[0].slice(3),r[4].split('（')[0]]))
  await openCard(cards.find(c=>c.id===row[0]),row[1],dict,places)
 }
}catch(e){$('message').textContent='已停止取用。'+e.message}
