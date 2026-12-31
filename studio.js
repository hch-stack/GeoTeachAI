import {inspect,match,combine,share} from './official-csv.js?v=15'
const $=id=>document.getElementById(id),args=new URLSearchParams(location.search)
for(const key of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'])args.delete(key)
const own=args.has('探究')||args.has('官方')||args.size===1&&args.get('custom')==='1',id=args.get('id')
let continents={},runtime,all,current,table,serial=0
const compact=matchMedia('(max-width: 800px)')
const official=args.has('官方')||args.has('探究')
function fitSettings(){
 $('mapSettings').open=!compact.matches||(own&&!official&&$('output').hidden)
}
compact.addEventListener('change',fitSettings)
function runtimeFailure(e){
 if(!e.runtime)return false
 $('alternatives').hidden=false
 status(e.message,true)
 return true
}
const charts={coordinates:'經緯網與定位圖',map:'分層設色圖',symbol:'比例符號圖',climate:'氣候圖',radius:'範圍計數',points:'震央分布圖',bar:'長條圖',line:'折線圖',scatter:'散布圖',pyramid:'人口金字塔'}
function status(s,error=false){$('notice').textContent=s;$('notice').classList.toggle('error',error)}
function clear(){
 serial++
 $('alternatives').hidden=true
 $('go').textContent='用 Python 製圖'
 if(!$('save').hidden)URL.revokeObjectURL($('save').href)
 $('save').hidden=$('output').hidden=true;$('values').replaceChildren();$('go').disabled=false
}
async function request(url,json=true){
 const r=await fetch(url,{signal:AbortSignal.timeout(45000)})
 if(!r.ok)throw Error('讀取資料失敗，請重新整理或查看原始來源。')
 return json?r.json():r.text()
}
async function init(){
 const src='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 const code=await request('chart.py?v=16',false)+(own?'\n'+await request('stat_plot.py?v=16',false):'')
 if(!window.loadPyodide)await new Promise((resolve,reject)=>{const s=document.createElement('script');s.src=src+'pyodide.js';s.onload=resolve;s.onerror=reject;document.head.append(s)})
 const py=await window.loadPyodide({indexURL:src});py.runPython(code);return py
}
async function python(){
 try{return await(runtime??=init())}catch(e){runtime=null;console.error(e);throw Object.assign(Error('無法載入瀏覽器製圖工具 Pyodide。請確認網路允許 cdn.jsdelivr.net，再重新整理。'),{runtime:true})}
}
function showRows(rows){
 if(!rows)return
 const box=document.createElement('details'),title=document.createElement('summary'),el=document.createElement('table')
 title.textContent='查看數值（'+rows.length+' 筆）'
 for(const row of rows){const tr=el.insertRow();for(const x of row)tr.insertCell().textContent=x}
 if(id==='R3901'&&rows.length===27){
  const a=document.createElement('a')
  a.textContent='下載 27 筆人口資料給 AI（JSON）'
  a.download='IBGE-4714-2022.json'
  const data={source:'IBGE SIDRA 4714 / 93',url:$('sidra').href,year:2022,fields:['聯邦單位代碼','名稱','常住人口（人）'],note:'總計保留聯邦區，州排名排除 53。',rows}
  a.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(data))
  $('values').append(a)
 }
 box.className='table';box.append(title,el);$('values').append(box)
}
async function run(){
 clear();const token=serial;$('go').disabled=true;$('go').textContent='製圖中…'
 try{
 status('啟動瀏覽器內的 Python，首次載入需要一些時間…')
 const py=await python()
 if(token!==serial)return
 let r=current,raw='',rows=[],geo={},origin='',overlay=null
 if(own){
  const type=$('type').value,credit=$('author').value.trim(),cols=[...$('fields').querySelectorAll('select')].map(s=>+s.value)
  if(!table||!credit||new Set(cols).size!==cols.length)throw Error('請選擇不同欄位並填寫來源、期間。')
  rows=table.map(a=>cols.map(n=>a[n]))
  if(type==='pyramid'&&rows.length>27)throw Error('人口金字塔最多 26 組。')
  if(type==='pyramid')rows[0]=['年齡組','男','女']
  r={params:{id:'custom',chart:type,scale:$('scale').value},title:charts[type],credit}
  if(type==='map'){
   const plan=mapPlan(rows.slice(1).map(row=>row[0]))
   if(plan.error)throw Error(plan.error)
   const mode=$('measure').value,unit=mode==='percent'?'%':$('unit').value.trim()
   if(!unit||mode!=='percent'&&/[%％]/.test(unit))throw Error('請填寫正確的單位。百分比請選百分比類型。')
   if(mode!=='percent'&&/[%％]/.test(rows[0][1]))throw Error('欄名含百分比，請確認數值類型。')
   const layers=[...$('ownChecks').querySelectorAll('input:checked')].map(c=>c.value)
   Object.assign(r.params,{scale:plan.scale,region:plan.group||null,mode,unit,layers})
   if(layers.length){
    overlay=await request(plan.scale==='world'?'overlay-world.json':'overlay-tw.json?v=13')
    if(plan.county)overlay.local=localAreas
   }
   geo=await request('geo/'+plan.scale+'.json')
   if(plan.group)geo=geo.filter(g=>continents[g[0]]===plan.group)
   if(plan.byRegion){
    // Merge geometry only. Python classifies the teacher's values once per continent.
    const regions=new Map()
    for(const [code,,point,rings] of geo){
     const region=continents[code]
     if(!region)continue
     if(!regions.has(region))regions.set(region,[region,region,point,[]])
     regions.get(region)[3].push(...rings)
    }
    geo=[...regions.values()]
   }
   if(plan.county)geo=geo.filter(g=>g[1].startsWith(plan.county))
   const names=new Set(geo.map(g=>g[plan.scale==='world'?0:1]))
   const missing=rows.slice(1).find(([k])=>!names.has(k.trim().toUpperCase().replaceAll('台','臺')))
   if(missing)throw Error('找不到「'+missing[0].slice(0,32)+'」的界線，請核對地名或代碼。')
   origin=plan.label+'。'
   if(plan.byRegion)origin+='每洲使用輸入比例，不平均各國數值。'
   if(plan.scale==='world')origin+='洲別依 Natural Earth，跨洲國家整體歸類，未分洲島嶼僅配對全球各國圖。'
   rows[0][1]=plan.label+' ｜ '+rows[0][1].replace(/[（(][%％][）)]$/,'')
   r.title=rows[0][1]+'（'+unit+'）'
   if(rows[0][1].length>($('audit').hidden?30:44))throw Error('請縮短欄名。')
  }
 }else{
  status('正在核對圖表與資料範圍…')
  if(id==='R3901'){
   const file=$('br').files[0]
   if(file&&file.size>1e6)throw Error('請選取 IBGE 原始 JSON。')
   if(file){raw=await file.text(); origin='自備檔案。'}
   else {
    try {
     const response=await fetch($('fallback').querySelector('a').href,{signal:AbortSignal.timeout(10000)})
     if(!response.ok)throw Error()
     raw=await response.text()
     origin='IBGE 官方服務。'
    } catch {
     if(token!==serial)return
     status('正在改查同一機構的 SIDRA 服務…')
     raw=await request($('sidra').href,false)
     origin='IBGE SIDRA 備援。'
    }
   }
  }else [rows,geo]=await Promise.all([request('api/'+id+'.json'),r.geo?request(r.geo==='districts'?'districts.json':'geo/'+r.geo+'.json'):{}])
 }
 if(token!==serial)return
 const mine=own&&r.params.chart==='map'
 py.globals.set('payload',JSON.stringify(mine?[r,rows,geo,overlay]:[r,raw,geo,rows]))
 const [svg,note,items]=JSON.parse(py.runPython(mine?'teacher_map(*json.loads(payload))':'render(*json.loads(payload))'))
 if(token!==serial)return
 $('output').src=$('save').href=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}))
 $('output').alt=r.title
 $('save').download=mine&&!$('audit').hidden ? r.title.replace(/[^a-zA-Z0-9一-鿿%‰]+/g,'-').replace(/-$/,'')+'.svg' : r.params.id+'-'+r.params.chart+'.svg'
 window.attachPrint?.($('save'),py,svg)
 $('output').hidden=$('save').hidden=false;status(origin+note);showRows(items)
 if(compact.matches)$('mapSettings').open=false
 if($('output').getBoundingClientRect().top<0)$('output').scrollIntoView({block:'start'})
 }catch(e){
 if(token!==serial)return
 if(runtimeFailure(e))return
 console.warn(e);status(e.name==='Error'?e.message:own&&$('type').value==='map'?'請確認地區與範圍相符、沒有重複或空值。百分比請填 0 至 100，總量不得為負。若只在疊圖時失敗，請檢查選錄地物是否涵蓋此區。':own?'請確認值為有限數字、沒有空白，折線圖第一欄須遞增，長條圖不接受負值或重複名稱。':'無法完成製圖。請查看資料來源及版本，未核實不會出圖。',true)
 }finally{if(token===serial){$('go').disabled=false;$('go').textContent=$('output').hidden?'用 Python 製圖':'重新製圖'}}
}
$('go').onclick=run
const names={chart:'圖表',country:'地區',top:'顯示筆數',scale:'尺度',county:'縣市',method:'分級方式',metric:'指標',year:'資料年度',center:'中心事件',km:'半徑（公里）',place:'樣點'}
function range(r,start,end){
 const years=r.meta?.years
 if(!years||!years.includes(start)||!years.includes(end)||start>=end)throw Error('請核對起迄年')
 const url=new URL(r.url)
 url.searchParams.set('from',start);url.searchParams.set('to',end)
 return {...r,params:{...r.params,from:start,to:end},url:url.href}
}
function yearControls(r){
 const years=r.meta?.years
 if(!years)return
 const a=r.params.from||years[0],b=r.params.to||years.at(-1)
 for(const first of [true,false]){
  const label=document.createElement('label'),sel=document.createElement('select')
  label.textContent=first?'起年':'迄年'
  for(const y of years)if(first?y<b:y>a)sel.add(new Option(y,y))
  sel.value=first?a:b
  sel.onchange=()=>{
   const next=range(r,first?sel.value:a,first?b:sel.value)
   history.replaceState(null,'',new URL(next.url).search);settings(next);run()
  }
  label.append(sel);$('options').append(label)
 }
}
function settings(r){
 $('studio').dataset.chartQuery=new URL(r.url).searchParams.toString()
 current=r;clear();$('options').replaceChildren()
 let subset=all
 for(const key of Object.keys(names)){
  const vals=new Set(subset.map(i=>i.params[key]||''))
  if(vals.size>1){
   let label=document.createElement('label'),sel=document.createElement('select')
   label.textContent=names[key]
   const display={...charts,county:'縣市',town:'鄉鎮市區',fixed:'固定級距',quantile:'分位數',total:'戶籍總人口',age65:'高齡人口','':'全臺'}
   for(const x of vals){
    const m=subset.find(i=>i.params[key]===x)?.meta
    sel.add(new Option((key==='country'?m?.place:key==='metric'?m?.field:null)||display[x]||x,x))
   }
   sel.value=r.params[key]||''
   const choices=subset
   sel.onchange=()=>{
    const next=choices.filter(i=>(i.params[key]||'')===sel.value)
    const score=i=>Object.keys(i.params).filter(k=>i.params[k]===r.params[k]).length
    let best=next.sort((a,b)=>score(b)-score(a))[0]
    if(r.params.from&&best.meta?.years)best=range(best,r.params.from,r.params.to)
    history.replaceState(null,'',new URL(best.url).search);settings(best);run()
   }
   label.append(sel);$('options').append(label)
  }
  subset=subset.filter(i=>i.params[key]===r.params[key])
 }
 yearControls(r)
 $('title').textContent=r.title;document.title=r.title+'｜GeoTeachAI';$('share').textContent='複製製圖連結'
 $('details').href='data/'+id+'.html';$('csv').hidden=id==='R3901';$('csv').href='samples/'+id+'.csv'
 $('fallback').hidden=id!=='R3901'
 $('process').textContent=r.credit+'。'+({C02:'以代碼配對世界銀行經濟體與底圖，缺資料留灰。',C08:'先加總同區人口。比例為 65 歲以上人口除以戶籍人口。圓面積依選定人數縮放。',C49:'同區高齡人口除以戶籍總人口，依原始比例製圖。',R3901:'檢核 27 個單位及資料版本，總數含聯邦區，州排名不含。'}[id]||(r.meta?.crop?'依行政區代碼與全名比對，圓的面積正比於'+r.meta.field+'。未列地區保留灰色。'+r.meta.limit:'只使用選定的統計範圍。請查看資料卡的期間、單位和限制。'))
}
$('share').onclick=async()=>{try{await navigator.clipboard.writeText(current.url);$('share').textContent='已複製連結'}catch{status(current.url)}}
$('br').onchange=run
const examples={map:'代碼,高齡人口比例\nJPN,28\nKOR,16\nCAN,18',bar:'行政區,戶數（戶）\n甲區,20\n乙區,40',line:'年份,樹木（棵）\n2022,35\n2023,42\n2024,39',scatter:'海拔（公尺）,溫度（°C）\n10,25\n300,22\n700,20',pyramid:'年齡,男,女\n0–19,30,31\n20–39,41,35\n40–59,53,54\n60+,23,25'}
const demos={
 world:examples.map,asia:'ISO3,高齡人口比例（%）\nJPN,28\nKOR,16\nTWN,20',
 continent:'大洲,高齡人口比例（%）\n亞洲,12\n非洲,5\n歐洲,21',
 county:'縣市,高齡人口比例（%）\n臺中市,16\n臺北市,21\n高雄市,19',
 town:'鄉鎮市區,高齡人口比例（%）\n臺中市東勢區,23\n臺中市西區,19\n彰化縣鹿港鎮,17'
}
function mapPlan(keys){
 const choice=$('scale').value
 const codes=keys.map(k=>k.trim().toUpperCase().replaceAll('台','臺'))
 if(!continents&&codes.some(k=>/^[A-Z]{3}$|洲$/.test(k)))return {error:'洲別載入失敗，請重新整理。'}
 if(continents&&Object.keys(continents).length===0&&codes.some(k=>/^[A-Z]{3}$|洲$/.test(k)))return {error:'正在讀取洲別，請稍後再試。'}
 const groups=new Set(Object.values(continents||{}).filter(Boolean))
 if(new Set(codes).size!==codes.length)return {error:'地區重複，請先選定單一年份，每區只留一筆。'}
 if(codes.every(k=>groups.has(k))&&['auto','continent'].includes(choice))
  return {scale:'world',label:'各洲比較',byRegion:true}
 if(codes.every(k=>/^[A-Z]{3}$/.test(k)&&Object.hasOwn(continents,k))){
  const set=new Set(codes.map(k=>continents[k]))
  const group=set.size===1&&choice!=='world'?continents[codes[0]]:''
  if(choice==='continent'&&!group)return {error:'請使用同一洲的國家代碼，或直接提供各洲的百分比。'}
  if(['auto','world','continent'].includes(choice))return {scale:'world',group,label:group?group+'各國':'全球各國'}
 }
 for(const [scale,label,re] of [['county','臺灣縣市',/^.{2}[縣市]$/],['town','臺灣鄉鎮市區',/^.{2}[縣市].+[鄉鎮市區]$/]]){
  if((choice==='auto'||choice===scale)&&codes.every(k=>re.test(k))){
   const county=scale==='town'&&choice==='auto'&&codes.every(k=>k.startsWith(codes[0].slice(0,3)))?codes[0].slice(0,3):''
   return {scale,county,label:county?county+'鄉鎮市區':label}
  }
 }
 return {error:'無法配對。請勿混用尺度。請用 ISO 三碼、洲名或含縣市的完整地名。'}
}
let localAreas={}
function previewScale(){
 const previous=new Set([ ...$('ownChecks').querySelectorAll('input:checked') ].map(c=>c.value))
 $('ownChecks').replaceChildren()
 $('ownLayers').hidden=true
 const select=$('fields').querySelector('select')
 if(!table||!select||$('type').value!=='map')return
 const plan=mapPlan(table.slice(1).map(a=>a[select.value]))
 if(!plan.error){
  const layers=plan.scale==='world'?(plan.byRegion?['rivers','latitude']:['rivers','latitude','cities']):['rivers','weather','streams','latitude','places','rail']
  const labels={rivers:'主要河段',weather:'氣象署測站',streams:'補充河段',latitude:'參考緯線',rail:'臺鐵車站',places:'城鎮',cities:'城市'}
  for(const k of layers){
   if(plan.county&&!Object.entries(localAreas).some(([name,row])=>name.startsWith(plan.county)&&row[k]))continue
   const label=document.createElement('label'),box=document.createElement('input')
   box.type='checkbox';box.value=k;box.checked=previous.has(k);box.style.width='auto'
   box.onchange=()=>{clear();status('圖層已調整，請重新製圖。')}
   label.style.display='inline-flex';label.style.marginRight='1rem';label.append(box,labels[k]);$('ownChecks').append(label)
  }
  $('ownLayers').hidden=!$('ownChecks').childElementCount
 }
 $('detected').textContent=plan.error||'將繪製「'+plan.label+'」，製圖時逐筆核對界線。'
}
function fields(){
 clear();$('fields').replaceChildren()
 if(!table)return
 const type=$('type').value,h=table[0],used=new Set()
 $('level').hidden=$('mapHelp').hidden=type!=='map'
 const labels=type==='map'?['地區或代碼',$('measure').value==='percent'?'比例（0 至 100）':'統計數值']:type==='pyramid'?['年齡組（由小到大）','男（人）','女（人）']:['橫軸或名稱','數值或縱軸']
 const hints=type==='map'?[/ISO|代碼|國家|縣市|鄉鎮|地區|行政區|大洲|洲名/i,/比例|占比|率|%|％/]:type==='pyramid'?[/年齡|age/i,/男|^male/i,/女|female/i]:[/年|日期|地區|地名|名稱|時間|year|name/i,/數值|人數|氣溫|人口|value/i]
 labels.forEach((v,j)=>{
 const l=document.createElement('label'),s=document.createElement('select');l.textContent=v
 h.forEach((name,i)=>s.add(new Option(name,i)))
 let best=h.findIndex((a,i)=>!used.has(i)&&hints[j].test(a))
 if(best<0)best=h.findIndex((a,i)=>!used.has(i))
 if(best>=0){used.add(best);s.value=best}
 l.append(s);$('fields').append(l);s.onchange=()=>{clear();previewScale();status('已調整欄位，請重新製圖。')}
 })
 previewScale()
 $('explain').textContent=type==='map'?($('measure').value==='percent'?'百分比請填 20 表示 20%，不加 %。':'請填寫數值單位。')+'國家用 ISO 三碼（如 JPN），同洲自動放大，跨洲顯示全球。洲別請填亞洲、歐洲等，直接使用所填比例。臺灣請填臺中市或臺中市東勢區等全名。未提供的地區會留灰。':type==='pyramid'?'年齡組由小到大排列，男女均為非負整數，最多 26 組。':'欄名須包含單位，請確認系統選擇。折線圖橫軸需為遞增數值。'
 status('讀到 '+(table.length-1)+' 筆。日期及百分比以原始儲存值為準，請先核對預覽、單位與時間。')
 showRows(table.slice(0,6));$('values').querySelector('summary').textContent='資料預覽（前五筆）';$('values').querySelector('details').open=true
}
function xml(s){
 if(!s)throw Error()
 const d=new DOMParser().parseFromString(s,'application/xml')
 if(d.querySelector('parsererror'))throw Error()
 return d
}
function sheet(files){
 const shared=files['xl/sharedStrings.xml']?[...xml(files['xl/sharedStrings.xml']).querySelectorAll('si')].map(n=>n.textContent):[]
 const page=xml(files['xl/workbook.xml']).querySelector('sheet')
 const rel=[...xml(files['xl/_rels/workbook.xml.rels']).querySelectorAll('Relationship')].find(n=>n.getAttribute('Id')===page.getAttribute('r:id'))
 const file=rel.getAttribute('Target').replace(/^\/?(xl\/)?/,'xl/')
 const out=[]
 for(const row of xml(files[file]).querySelectorAll('sheetData row')){
 const cells=[]
 for(const c of row.querySelectorAll('c')){
 const match=/^([A-Z]{1,2})\d+$/.exec(c.getAttribute('r'))
 if(!match||c.querySelector('f')||['e','b'].includes(c.getAttribute('t')))throw Error()
 const i=[...match[1]].reduce((a,v)=>a*26+v.charCodeAt(0)-64,0)-1
 if(i>=30)throw Error()
 const v=c.querySelector('v')?.textContent||''
 cells[i]=c.getAttribute('t')==='s'?shared[Number(v)]:c.querySelector('is')?.textContent||v
 }
 if(cells.length)out.push(Array.from(cells,v=>v||''))
 }
 return out
}
function clearPair(){
 const csv=$('pairCSV')
 if(csv)URL.revokeObjectURL(csv.href)
 $('paired').replaceChildren()
 $('pairDownloads')?.remove()
}
function resetAudit(){
 $('audit').hidden=$('provenance').hidden=true
 clearPair()
 $('compare').replaceChildren()
 for(const k of ['author','type','measure','unit'])$(k).disabled=false
}
async function snapshot(key,refs,py){
 if(!Object.hasOwn(refs,key)||!/^[a-z][a-z0-9]*$/.test(key))throw Error('製圖 CSV｜沒有對應的官方資料。')
 const res=await fetch('official/'+key+'.csv',{signal:AbortSignal.timeout(30000)})
 if(!res.ok)throw Error('製圖 CSV｜請重新載入官方檔案。')
 const bytes=await res.arrayBuffer()
 const digest=await crypto.subtle.digest('SHA-256',bytes)
 const hash=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
 const ref=refs[key]
 if(hash!==ref.csv_sha256)throw Error('製圖 CSV｜官方節錄版本不符，已停止製圖。')
 py.globals.set('reference_text',new TextDecoder().decode(bytes))
 const data=inspect(JSON.parse(py.runPython('json.dumps(list(csv.reader(io.StringIO(reference_text.strip()))))')))
 if(data.values.size!==ref.rows||data.title!==ref.title||data.year!==ref.year||data.unit!==ref.unit||data.agency!==ref.agency||data.url!==ref.source||data.kind!==ref.kind)throw Error('製圖 CSV｜來源記錄不一致。')
 return data
}
function pairTable(a,b,result,names){
 const box=$('paired'),detail=document.createElement('details'),summary=document.createElement('summary')
 summary.textContent='查看共同地區的兩組原值（'+result.pairs.length+' 筆）'
 const rows=document.createElement('table')
 const label=r=>r.year+' '+r.title+'（'+r.unit+'）'
 for(const [k,x,y] of [['地區',label(a),label(b)],...result.pairs]){
  const tr=rows.insertRow()
  for(const s of [names[k]||k,x,y])tr.insertCell().textContent=s
 }
 detail.style.overflowX='auto'
 detail.append(summary,rows)
 box.append(detail)
 // Serialize only paired rows, including codes. Protect spreadsheet text cells.
 const quote=value=>'"'+String(value).replace(/^([=+@-])(?![0-9.]+$)/,"'$1").replaceAll('"','""')+'"'
 const csv=[['地區代碼','地區',label(a),label(b)],...result.pairs.map(([k,x,y])=>[k,names[k]||k,x,y])]
 const save=document.createElement('a')
 save.id='pairCSV'
 save.href=URL.createObjectURL(new Blob(['\uFEFF',csv.map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 save.download=('共同地區-'+a.year+'-'+a.title+'-'+b.year+'-'+b.title).replace(/[^a-zA-Z0-9一-鿿-]+/g,'-').slice(0,72)+'.csv'
 save.textContent='下載共同地區 CSV（'+result.pairs.length+' 筆）'
 const downloads=document.createElement('div')
 downloads.id='pairDownloads'
 downloads.className='actions'
 downloads.append(save)
 box.after(downloads)
 for(const source of [a,b]){
   const anchor=document.createElement('a')
   anchor.href=source.url;anchor.target='_blank';anchor.rel='noopener noreferrer'
   anchor.textContent=source.year+' '+source.title+' 原始來源'
   if(anchor.protocol==='https:')downloads.append(anchor)
 }
}
async function standard(data,py,token,preset=null){
 const refs=preset?.refs||await request('official/sources.json?v=10')
 const scope=/^[A-Z]{3}$/.test(data.values.keys().next().value)?'world':data.values.keys().next().value.length===3?'county':'town'
 const key=Object.keys(refs).find(k=>refs[k].title===data.title&&refs[k].year===data.year&&refs[k].scope===scope)
 let note='來源為檔案自述，尚未查證。'
 if(key){
  if(!preset)match(data,await snapshot(key,refs,py))
  note='逐筆符合本站保存的官方節錄，非即時查證。'+refs[key].limit
 }
 if(token!==serial)return
 const menu=$('compare'),choices=new Map()
 menu.add(new Option('使用原值','raw'))
 if(key){
  for(const [k,ref] of Object.entries(refs)){
   const same=refs[key].same_indicator.includes(k)
   if(same?ref.year>=data.year:!refs[key].same_year.includes(k))continue
   const value=same&&Number(data.year)-Number(ref.year)===1?'diff':k
   choices.set(value,k)
   menu.add(new Option(same?'減去 '+ref.year+' 年原值':'並列'+ref.title,value))
  }
 }
 if(data.mode==='amount'&&data.unit==='人'&&data.year==='2025'&&/戶籍/.test(data.title)&&/年底|年末/.test(data.title))
  menu.add(new Option('確認為年底戶籍人口子群，計算占比','share'))
 if(preset?.other){
  const choice=[...choices.keys()].find(v=>choices.get(v)===preset.other)
  if(!choice)throw Error('製圖 CSV｜比較條件不符。')
  menu.value=choice
 }
 $('compareLabel').hidden=menu.options.length===1
 $('audit').hidden=$('provenance').hidden=false
 $('evidence').textContent=note+' '+data.agency+' '+data.year+' 年 · '+data.url
 $('type').value='map';$('scale').value='auto'
 for(const k of ['author','type','measure','unit'])$(k).disabled=true
 async function prepare(){
  clear();const v=serial
  clearPair()
  table=null;$('fields').replaceChildren();$('formula').textContent=$('comparisonSummary').textContent=''
  let {title,mode,unit}=data,values=[...data.values],credit=data.agency+' '+data.year+(key?'':'（待查證）')
  try{
   const other=choices.get(menu.value)
   if(other){
    const b=await snapshot(other,refs,py)
    const result=combine(data,b),names=refs[key].scope==='world'?await request('geo/world-tw.json'):{}
    if(v!==serial)return
    values=result.values
    if(result.delta){
     title+='差額（'+data.year+' 年減 '+b.year+' 年）';credit+=' − '+b.year
     if(mode==='percent')unit='百分點'
     mode='intensity'
    }
    $('formula').textContent=(result.delta?data.year+' 年減 '+b.year+' 年，單位為'+unit:'地圖只畫第一項。兩項只並列，無法據此推論因果')+'。共同地區 '+values.length+' 筆。'+(result.excluded.length?'排除未配對地區 '+result.excluded.join('、')+'。':'')+b.agency+' '+b.year+' 年 · '+b.url+' '+refs[other].limit
    $('comparisonSummary').textContent=(result.delta?data.year+' 年減 '+b.year+' 年（'+unit+'）':'地圖顯示第一項，兩項數值可下載比對')+'。共同地區 '+values.length+' 筆，未配對 '+result.excluded.length+' 筆。'
    pairTable(data,b,result,names)
    if(!result.delta&&preset&&data.mode!=='amount'&&b.mode!=='amount'){
     await loadQuestion(py)
     if(v!==serial)return
     py.globals.set('pair_json',JSON.stringify(result.pairs))
     const rho=py.runPython('rank_association(json.loads(pair_json))')
     if(rho!=null)$('formula').textContent+=' 共同地區的斯皮爾曼等級相關係數為 '+rho+'，各區等權。此數值描述排序關係，不能推論因果。'
    }
    if(!result.delta&&preset){
     const swap=new URL(location.href)
     swap.search=new URLSearchParams(args).toString()
     swap.searchParams.set('官方',officialName(refs[other]))
     swap.searchParams.set('比較',officialName(refs[key]))
     swap.hash='map'
     const link=document.createElement('a')
     link.href=swap.href;link.textContent='改看另一張圖（相同地區）'
     $('paired').prepend(link)
    }
   }else if(menu.value==='share'){
    values=share(data,await request('api/C08.json'))
    title+='占比';mode='percent';unit='%';credit+='／內政部 C08'
    $('formula').textContent='子群人數 ÷ 同區 2025 年底戶籍人口 × 100。請確認統計口徑相同。'
   }
   if(v!==serial)return
   if(preset){
    const hi=Math.max(...values.map(x=>Number(x[1]))),lo=Math.min(...values.map(x=>Number(x[1])))
    const labelsFor=n=>values.filter(x=>Number(x[1])===n).map(x=>x[0]).join('、')
    $('formula').textContent+=' 有資料地區中最高為 '+labelsFor(hi)+'（'+hi+unit+'），最低為 '+labelsFor(lo)+'（'+lo+unit+'）。'
    const link=new URL(location.href)
    link.search=new URLSearchParams(args).toString()
    link.searchParams.delete('比較')
    link.hash='map'
    if(other)link.searchParams.set('比較',officialName(refs[other]))
    history.replaceState(null,'',link)
    if(!other||refs[other].year===data.year)title=data.year+' 年 '+title
    $('title').textContent=title+'（'+unit+'）'
    document.title=$('title').textContent+'｜GeoTeachAI'
   }
   $('measure').value=mode;$('unit').value=unit;$('unitLabel').hidden=mode==='percent';$('author').value=credit
   table=[['地區',title],...values];fields()
   $('fields').querySelectorAll('select').forEach((s,i)=>{s.value=i;s.disabled=true})
   return true
  }catch(e){if(v===serial)status(e.message,true)}
 }
 menu.onchange=async()=>{if(await prepare()&&preset)await run()}
 return prepare()
}
const officialName=r=>r.year+'年'+({world:'全球',county:'臺灣縣市',town:'臺灣鄉鎮市區'}[r.scope])+r.title
let questionModule
async function loadQuestion(py){
 if(!questionModule)questionModule=request('official/intent.py?v=12a',false).then(code=>py.runPython(code))
 await questionModule
}
async function officialMap(){
 clear();const token=serial
 $('go').disabled=true
 $('title').textContent='用官方統計製圖'
 $('rows').value=''
 status('正在核對資料來源和檔案版本…')
 try{
  if(args.getAll('官方').length!==1||args.size!==1+Number(args.has('比較'))+Number(args.has('圖層'))||!args.get('官方')||args.has('比較')&&!args.get('比較'))throw Error()
  const refs=await request('official/sources.json?v=10')
  const keyFor=name=>Object.keys(refs).find(k=>officialName(refs[k])===name.replaceAll('台','臺'))
  const key=keyFor(args.get('官方')),other=args.has('比較')?keyFor(args.get('比較')):null
  if(!key||other===undefined)throw Error()
  const requested=args.has('圖層')?args.get('圖層').split(','):[]
  const valid=refs[key].scope==='world'?['cities','rivers','latitude']:['weather','rail','places','streams','latitude','rivers']
  if(requested.length>2||new Set(requested).size!==requested.length||requested.some(k=>!valid.includes(k)))throw Error('製圖 CSV｜請確認地區與圖層。')
  const py=await python()
  const data=await snapshot(key,refs,py)
  if(token!==serial)return
  if(await standard(data,py,token,{refs,other})){
   const checks=[...$('ownChecks').querySelectorAll('input')]
   if(requested.some(k=>!checks.some(c=>c.value===k)))throw Error('製圖 CSV｜圖層無法套用。')
   for(const c of checks)c.checked=requested.includes(c.value)
   await run()
  }
 }catch(e){
  if(token===serial&&!runtimeFailure(e))status(e.message?.startsWith('製圖 CSV')?e.message:'無法核對官方製圖條件，請從官方資料清單重新選擇。',true)
 }
}
async function read(file,demo=false){
 resetAudit()
 if(args.has('官方'))history.replaceState(null,'','?custom=1#map')
 clear();const token=serial;table=null;$('fields').replaceChildren();$('author').value=demo?'教學虛構示例':''
 try{
 status('正在辨識欄位…')
 if(file&&file.size>2000000)throw Error()
 const py=await python()
 if(token!==serial)return
 let rows
 if(file&&/\.xlsx$/i.test(file.name)){
 const data=new Uint8Array(await file.arrayBuffer());let binary=''
 for(let i=0;i<data.length;i+=16000)binary+=String.fromCharCode(...data.subarray(i,i+16000))
 py.globals.set('input_data',btoa(binary));rows=sheet(JSON.parse(py.runPython('xlsx_xml(input_data)')))
 }else{
 const s=file?new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer()):$('rows').value
 if(s.length>2000000)throw Error()
 py.globals.set('input_data',s);rows=JSON.parse(py.runPython("json.dumps(list(csv.reader(io.StringIO(input_data.strip()),strict=True)))"))
 }
 if(token!==serial)return
 const h=rows[0].map(x=>x.trim())
 if(rows.length<3||rows.length>501||h.length<2||h.length>30||new Set(h).size!==h.length||h.some(x=>!x)||rows.some(a=>a.length!==h.length))throw Error()
 rows[0]=h
 const data=inspect(rows)
 if(data){await standard(data,py,token);return}
 table=rows
 if(!demo)$('type').value=($('type').value==='map'||(h.some(x=>/比例|占比|%|％/.test(x))&&h.some(x=>/ISO|縣市|鄉鎮|行政區|大洲/i.test(x))))?'map':h.some(x=>/男/.test(x))&&h.some(x=>/女/.test(x))?'pyramid':/年|year/i.test(h[0])?'line':'bar'
 fields()
 }catch(e){if(token===serial&&!runtimeFailure(e))status(e.message?.startsWith('製圖 CSV')?e.message:'無法讀取。請用 UTF-8 CSV 或無公式的 .xlsx，至少兩筆、欄名不重複，勿合併儲存格。',true)}
}
async function start(){
 if(!args.size)return
 $('studio').hidden=false;$('home').hidden=true
 fitSettings()
 if(official){
  $('studio').classList.add('official-map')
  $('sampleScale').replaceChildren()
  $('studio').querySelector('.trail').href='official/'
  $('studio').querySelector('.trail').textContent='← 選擇官方統計與年份'
 }
 if(own){
 $('title').textContent='用自己的資料畫圖';
 $('share').hidden=$('details').hidden=true;$('local').hidden=false
 $('csv').hidden=true
 $('process').textContent=official?'官方資料來自本站保存的 CSV 節錄，製圖前會核對檔案版本。':'Excel 與 CSV 在瀏覽器內讀取。日期請改為數字年份或月份，Excel 格式化欄位會讀取原值。'
 for(const type of Object.keys(examples))$('type').add(new Option(type==='map'?'統計地圖（分層設色或比例符號）':charts[type],type))
 const initial=own&&(args.has('探究')||args.has('官方')||location.hash==='#map')?'map':'line'
 $('type').value=initial;$('rows').value=official?'':examples[initial]
 const locations=request('geo/continents.json').then(data=>{continents=data;previewScale()}).catch(()=>{continents=null;previewScale()})
 if(!official)$('sampleScale').onchange=()=>{
  const key=$('sampleScale').value
  $('sampleScale').value=''
  if(!key)return
  if(($('file').files.length||![...Object.values(demos),...Object.values(examples)].includes($('rows').value))&&!confirm('要用範例取代目前的資料嗎？'))return
  $('file').value='';$('scale').value='auto';$('rows').value=demos[key];read(null,true)
 }
 request('local-layers.json?v=13').then(d=>{localAreas=d.areas;previewScale()}).catch(()=>status('局部圖層載入失敗，仍可使用統計底圖。'))
 $('measure').onchange=()=>{
  clear();$('unitLabel').hidden=$('measure').value==='percent'
  const l=$('fields').querySelectorAll('label')[1]
  if(l)l.firstChild.textContent=$('measure').value==='percent'?'比例（0 至 100）':'統計數值'
  $('explain').textContent=$('measure').value==='percent'?'填 20 表示 20%，不加 %。':'請確認單位與欄位相符。總量不可為負值。'
 }
 $('unit').oninput=clear
 $('scale').onchange=()=>{clear();previewScale();status('範圍已變更，請檢查地區欄位。')}
 $('file').onchange=()=>{if($('file').files.length){$('rows').value='';read($('file').files[0])}}
 $('rows').oninput=()=>{resetAudit();clear();table=null;$('detected').textContent='';$('file').value='';$('fields').replaceChildren();$('author').value='';status('請按辨識欄位。')}
 $('read').onclick=()=>read(null)
 $('author').oninput=()=>{clear();status('請重新製圖。')}
 $('type').onchange=()=>{if([...Object.values(examples),...Object.values(demos)].includes($('rows').value)&&$('author').value==='教學虛構示例'){$('rows').value=examples[$('type').value];read(null,true)}else fields()}
 if(args.has('探究')){
  $('rows').value='';$('go').disabled=true;$('title').textContent='依問題選擇製圖資料'
  if(args.size!==1||!args.get('探究')||args.get('探究').length>350)return status('請只輸入一個簡短問題。',true)
  try{
   status('正在確認地區、年份、指標和圖層…')
   const [py,finder]=await Promise.all([python(),request('official/finder.json?v=10',false)])
   await loadQuestion(py)
   py.globals.set('teacher_request',JSON.stringify([args.get('探究'),JSON.parse(finder)]))
   const result=JSON.parse(py.runPython('json.dumps(resolve(*json.loads(teacher_request)),ensure_ascii=False)'))
   if(result.action==='browser'){
    const dest=new URL(result.map)
    if(dest.origin!=='https://hch-stack.github.io'||dest.pathname!=='/GeoTeachAI/stats.html')throw Error()
    location.replace('stats.html'+dest.search)
    return
   }
   if(result.action!=='resolved'){
    status(result.ask,true)
    $('title').textContent='製圖前需要確認'
    return
   }
   args.delete('探究');args.set('官方',result.labels[0])
   if(result.labels[1])args.set('比較',result.labels[1])
   if(result.layers.length)args.set('圖層',result.layers.join(','))
  }catch(e){if(runtimeFailure(e))return;return status('未能讀取問題或目錄，請重新載入，或從官方資料清單選擇。',true)}
 }
 if(args.has('官方')){await locations;return officialMap()}
 $('paste').open=true
 return read(null,true)
 }
 try{
 const manifest=await request('routes.json')
 if(!Object.hasOwn(manifest,id))throw Error()
 all=await request('api/'+id+'-links.json')
 const hasRange=args.has('from')||args.has('to'),a=args.get('from'),b=args.get('to')
 if(hasRange){
  if(args.getAll('from').length!==1||args.getAll('to').length!==1)throw Error()
  args.delete('from');args.delete('to')
 }
 let r=all.find(r=>Object.keys(r.params).length===args.size&&Object.entries(r.params).every(([k,v])=>args.get(k)===v))
 if(!r)throw Error()
 if(hasRange)r=range(r,a,b)
 settings(r);run()
 }catch{status('未取得相符設定。請檢查連線、地區、年份及圖種，或回到可製圖資料重新選擇。',true);$('title').textContent='沒有製圖';$('go').hidden=$('share').hidden=$('details').hidden=true}
}
start()
