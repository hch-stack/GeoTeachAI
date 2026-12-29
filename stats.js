const el=id=>document.getElementById(id)
const hints={
 shade:'顏色依有資料的區域分級。切換地區後會重新分級，請以各圖圖例為準。',
 symbol:'符號大小表示數量級別。圓心是行政區代表點，符號可能重疊。',
 dot:'每點代表一定數量。點位在區內隨機配置，不能當作實際住址或耕地。',
 contour:'由 0.25° 高程格網估算等值線，適合看大範圍地形。'
}
let catalog,index,selected,version=0,runtime,blob
const names={density:'人口密度',age65:'65 歲以上人口',total:'總人口',rate:'高齡人口比例'}
const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
async function load(path,raw=false){
 const res=await fetch(path,{signal:AbortSignal.timeout(45000)})
 if(!res.ok)throw Error(path)
 return raw?res.text():res.json()
}
async function python(){
 const script=document.createElement('script')
 script.src=base+'pyodide.js'
 if(!window.loadPyodide)await new Promise((ok,no)=>{script.onload=ok;script.onerror=no;document.head.append(script)})
 const [py,code,extra]=await Promise.all([window.loadPyodide({indexURL:base}),load('chart.py',true),load('stat_plot.py',true)])
 py.runPython(code+'\n'+extra)
 return py
}
const dataset=r=>r.id+' '+r.year
function choose(id,options,current){
 const select=el(id)
 select.replaceChildren(...Array.from(options,([value,label])=>new Option(label,value)))
 if(options.has(current))select.value=current
 select.disabled=options.size<2
 return select.value
}
function configure(entry,updateURL=true){
 version++
 if(blob)URL.revokeObjectURL(blob)
 el('done').hidden=true
 el('copy').textContent='複製製圖連結'
 const kind=el('kind').value
 let rows=Object.entries(catalog).filter(([,r])=>r.kind===kind)
 const choices=new Map(rows.map(([,r])=>[dataset(r),r.id+' · '+(r.id==='ETOPO'?'地形與海深':r.id.startsWith('FARM')?r.title.split('｜')[0].replace(/^\d{4} /,'')+(r.geo==='town'?'・鄉鎮':'・縣市'):r.geo==='world'?r.title.split(' · ')[0]:r.metric==='density'?'臺灣人口密度':r.id==='C49'?'臺中市人口':'臺灣人口')+(r.id==='C02'?'':' · '+r.year)]))
 const key=choose('dataset',choices,entry?dataset(entry):el('dataset').value)
 rows=rows.filter(([,r])=>dataset(r)===key)
 const area=choose('area',new Map(rows.map(([,r])=>[r.area,index.areas[r.area]||r.county||r.title.split('｜')[0]])),entry?.area||el('area').value)
 rows=rows.filter(([,r])=>r.area===area)
 const metric=choose('metric',new Map(rows.map(([,r])=>[r.metric||'value',names[r.metric]||r.title.split('｜').pop()])),entry?.metric||el('metric').value)
 const [slug,r]=rows.find(([,r])=>(r.metric||'value')===metric)
 selected=r
 if(updateURL)history.replaceState(null,'','?map='+encodeURIComponent(slug))
 el('source').href=r.source
 el('legend').textContent=hints[kind]+' '+(r.limit||'')
 el('draw').disabled=el('copy').disabled=false
 el('status').textContent='已選好「'+r.title+'」。'
}
async function draw(){
 const ticket=++version,r=selected
 el('done').hidden=true
 el('draw').disabled=true
 el('status').textContent='瀏覽器正在用 Python 製圖，首次載入需要一些時間…'
 try{
  const [py,data,geo,groups]=await Promise.all([
   runtime??=python().catch(e=>{runtime=null;throw e}),
   load(r.box?'spatial/relief.json':'api/'+r.id+'.json'),
   r.geo?load('geo/'+r.geo+'.json'):[],r.region?load('geo/continents.json'):null])
  if(ticket!==version)return
  const shapes=groups?geo.filter(g=>groups[g[0]]===r.region):geo
  py.globals.set('payload',JSON.stringify([r,data,shapes,r.credit]))
  const [svg,note,table]=JSON.parse(py.runPython('stat_render(*json.loads(payload))'))
  if(blob)URL.revokeObjectURL(blob)
  blob=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}))
  el('preview').alt=r.title
  el('preview').src=el('download').href=blob
  el('download').download=r.id+'-'+r.year+'-'+r.area+'-'+r.kind+'.svg'
  window.attachPrint?.(el('download'),py,svg)
  el('values').replaceChildren()
  for(const row of table){const tr=el('values').insertRow();for(const value of row)tr.insertCell().textContent=value}
  el('credit').textContent=r.credit
  el('note').textContent=note
  el('status').textContent='已完成 · '+table.length+(r.box?' 個等值線高度':' 筆資料')+'。'+note
  el('done').hidden=false
 }catch(e){
  console.warn(e)
  if(ticket===version)el('status').textContent='資料或 Python 無法載入或配對，已停止製圖。請查來源或重新連線。'
 }finally{if(ticket===version)el('draw').disabled=false}
}
el('draw').onclick=draw
el('zoom').onclick=()=>{el('zoom').textContent=el('result').classList.toggle('large')?'顯示全圖':'放大地圖'}
el('copy').onclick=async()=>{
 const url=selected.url
 try{await navigator.clipboard.writeText(url);if(selected.url===url)el('copy').textContent='已複製連結'}
 catch{el('status').textContent=url}
}
async function worldChart(key){
 const match=/^(WB-[A-Z0-9_.-]+)-(\d{4})-value-shade-world$/.exec(key)
 if(!match)return false
 const [,id,year]=match
 const years=await load('explore/world-years.json')
 if(!Object.hasOwn(years,id)||!years[id].includes(year))return false
 location.replace('core.html?'+new URLSearchParams({id,plot:year}))
 return true
}
try{
 ;[catalog,index]=await Promise.all([load('api/stat-all.json'),load('api/stat-maps.json')])
 const args=new URLSearchParams(location.search),key=args.get('map')
 for(const tag of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'])args.delete(tag)
 const valid=args.size===1&&Object.hasOwn(catalog,key)
 if(!valid&&args.size===1&&args.has('map')&&await worldChart(key)){
  el('status').textContent='已核對世界銀行指標與年份，正在開啟全球地圖。'
 }else{
 el('kind').disabled=false
 for(const id of ['kind','dataset','area','metric'])el(id).onchange=()=>configure()
 const r=catalog[valid?key:'C08-2025-rate-shade-county']
 el('kind').value=r.kind
 configure(r,valid||!args.size)
 if(args.size&&!valid){
  el('status').textContent='連結不在目錄內，未製圖。請重新選擇資料。'
  el('draw').disabled=el('copy').disabled=true
 }else draw()
 }
}catch(e){console.warn(e);el('status').textContent='無法讀取製圖目錄，請重新整理。'}
