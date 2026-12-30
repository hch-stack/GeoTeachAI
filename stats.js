const el=id=>document.getElementById(id)
const hints={
 point:'僅供樣點或設施定位，不代表周邊地區。',
 extent:'矩形標示資料範圍，不是現象的實際界線。',
 route:'連線表示地形剖面的取樣路線。',
 proportional:'圓面積與數量成正比，圓心僅供定位。',
 shade:'顏色依有資料的區域分級。切換地區後分級可能不同，請以各圖圖例為準。',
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
 const [py,code,extra]=await Promise.all([window.loadPyodide({indexURL:base}),load('chart.py',true),load('stat_plot.py?v=9',true)])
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
const checks=Array.from(el('extras').querySelectorAll('input'))
function allowed(r){
 if(r.engine)return r.layers
 if(r.kind==='contour'||r.county)return []
 return r.geo==='world'?['rivers','latitude','cities']:['rivers','latitude']
}
function configure(entry,updateURL=true,requested=null){
 version++
 el('result').classList.remove('large');el('zoom').textContent='放大地圖'
 if(blob)URL.revokeObjectURL(blob)
 el('done').hidden=true
 el('copy').textContent='複製製圖連結'
 const kind=el('kind').value
 let rows=Object.entries(catalog).filter(([,r])=>r.kind===kind)
 const choices=new Map(rows.map(([,r])=>[dataset(r),r.id+' · '+(r.engine?r.label:r.id==='ETOPO'?'地形與海深':r.id.startsWith('FARM')?r.title.split('｜')[0].replace(/^\d{4} /,'')+(r.geo==='town'?'・鄉鎮':'・縣市'):r.geo==='world'?r.title.split(' · ')[0]:r.metric==='density'?'臺灣人口密度':r.id==='C49'?'臺中市人口':'臺灣人口')+(r.id==='C02'?'':' · '+r.year)]))
 const key=choose('dataset',choices,entry?dataset(entry):el('dataset').value)
 rows=rows.filter(([,r])=>dataset(r)===key)
 const area=choose('area',new Map(rows.map(([,r])=>[r.area,r.engine?r.area:index.areas[r.area]||r.county||r.title.split('｜')[0]])),entry?.area||el('area').value)
 rows=rows.filter(([,r])=>r.area===area)
 const metric=choose('metric',new Map(rows.map(([,r])=>[r.metric||'value',r.engine?r.metric:names[r.metric]||r.title.split('｜').pop()])),entry?.metric||el('metric').value)
 const [slug,r]=rows.find(([,r])=>(r.metric||'value')===metric)
 if(entry&&r!==entry)throw Error('目錄配對不一致')
 const available=allowed(r)
 const layers=requested??checks.filter(c=>c.checked&&available.includes(c.value)).map(c=>c.value)
 const invalid=layers.length!==new Set(layers).size||layers.some(k=>!available.includes(k))
 for(const c of checks){
  c.disabled=c.parentNode.hidden=!available.includes(c.value)
  c.checked=layers.includes(c.value)
 }
 el('support').textContent=available.length?(r.geo==='world'?'緯線選錄赤道、南北緯 23.5°、45°、65°。城市為選錄參考點。':'緯線為北緯 23.5°。河段僅選錄本島部分河川。'):'這張圖僅支援原始底圖。'
 selected={...r,layers,url:location.origin+location.pathname+'?map='+encodeURIComponent(slug)+(layers.length?'&layers='+layers.join(','):'')}
 if(invalid){
  el('status').textContent='圖層重複或不適用於所選範圍。請重新選擇圖層或資料。'
  el('draw').disabled=el('copy').disabled=true
  return
 }
 if(updateURL)history.replaceState(null,'',selected.url)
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
  const [py,data,geo,groups,overlay]=await Promise.all([
   runtime??=python().catch(e=>{runtime=null;throw e}),
   load(r.engine?r.dataPath:r.box?'spatial/relief.json':'api/'+r.id+'.json'),
   r.geo?load('geo/'+r.geo+'.json'):[],!r.engine&&r.region?load('geo/continents.json'):null,
   r.layers.length?load('overlay-'+(r.geo==='world'?'world':'tw')+'.json'):null])
  if(ticket!==version)return
  const shapes=groups?geo.filter(g=>groups[g[0]]===r.region):geo
  if(r.engine){
   if(!['regions','points','local'].includes(r.engine))throw Error('未知的製圖模式')
   const src=await load('studio_'+r.engine+'.py?v=10',true)
   if(ticket!==version)return
   py.globals.set('addon_src',src)
   py.globals.set('payload',JSON.stringify([r,data,geo,overlay]))
  }else py.globals.set('payload',JSON.stringify([r,data,shapes,r.credit,overlay]))
  const [svg,note,table]=JSON.parse(py.runPython(r.engine?`scope=globals().copy()
scope["__name__"]="studio_runtime"
exec(addon_src,scope)
scope["render"](*json.loads(payload))`:'stat_render(*json.loads(payload))'))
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
 const extras=await load('studio/extra.json?v=10')
 for(const rows of Object.values(extras))for(const r of rows)catalog[r.slug]=r
 for(const [k,label] of Object.entries({point:'位置圖 · 找樣點或車站',extent:'範圍圖 · 看資料涵蓋區域',route:'剖面路線圖 · 找取樣位置',proportional:'比例符號圖 · 看總量'})){
  index.kinds[k]=label
  el('kind').add(new Option(label,k))
 }
 const lookup=el('lookup'),matches=el('matches')
 lookup.oninput=()=>{
  matches.replaceChildren()
  const tokens=lookup.value.trim().toLowerCase().replaceAll('台','臺').split(/\s+/)
  if(!tokens[0])return
  const found=Object.values(catalog).filter(r=>{
   const text=[r.id,r.label,r.title,r.year,index.areas[r.area]||r.county||r.area,index.kinds[r.kind]].join(' ').toLowerCase().replaceAll('台','臺')
   return tokens.every(t=>text.includes(t))
  })
  matches.textContent=found.length?'共 '+found.length+' 組，點選後再按製圖。'+(found.length>6?'僅列前六組，可再輸入年份縮小範圍。':''):'找不到符合的地圖，請改用其他關鍵字。'
  for(const r of found.slice(0,6)){
   const btn=document.createElement('button')
   btn.type='button'
   btn.textContent=[r.id,r.title,index.areas[r.area]||r.county||r.area,index.kinds[r.kind]].join(' · ')
   btn.onclick=()=>{el('kind').value=r.kind;configure(r,true,[]);matches.replaceChildren();lookup.value='';el('draw').focus()}
   matches.append(btn)
  }
 }
 if(el('inspect')){
  const result=el('inspection'),verified=el('verified')
  el('candidate').oninput=()=>{verified.hidden=true;result.textContent=''}
  el('inspect').onsubmit=event=>{
   event.preventDefault()
   verified.hidden=true
   try{
    const u=new URL(el('candidate').value)
    if(u.origin!=='https://hch-stack.github.io'||!['/GeoTeachAI/studio.html','/GeoTeachAI/stats.html'].includes(u.pathname)||u.hash||u.username||u.password)throw Error()
    const {key,layers,valid}=parseMap(u)
    if(!valid)throw Error()
    const r=catalog[key]
    if(layers.some(k=>!allowed(r).includes(k))||layers.length!==new Set(layers).size)throw Error()
    const names=layers.map(k=>checks.find(c=>c.value===k).parentNode.textContent)
    result.textContent=[r.title,index.areas[r.area]||r.county||r.area,index.kinds[r.kind],names.join('、')||'無附加圖層','請核對是否符合你的需求。'].join(' · ')
    verified.href='studio.html?map='+encodeURIComponent(key)+(layers.length?'&layers='+layers.join(','):'')
    verified.hidden=false
   }catch{result.textContent='無法確認這組網址。請檢查網站、圖號與適用圖層，或從下方選擇資料。'}
  }
 }
 const {args,key,layers,valid}=parseMap(location)
 function parseMap(url){
 const args=new URLSearchParams(url.search),key=args.get('map')
 for(const tag of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'])args.delete(tag)
 const layers=args.has('layers')?args.get('layers').split(','):[]
 const valid=args.size===(args.has('layers')?2:1)&&args.getAll('map').length===1&&Object.hasOwn(catalog,key)&&!url.hash
 return {args,key,layers,valid}
 }
 for(const c of checks)c.onchange=()=>configure()
 if(!valid&&!location.hash&&args.size===1&&args.has('map')&&await worldChart(key)){
  el('status').textContent='已核對世界銀行指標與年份，正在開啟全球地圖。'
 }else{
 el('kind').disabled=false
 for(const id of ['kind','dataset','area','metric'])el(id).onchange=()=>configure()
 const r=catalog[valid?key:'C08-2025-rate-shade-county']
 el('kind').value=r.kind
 configure(r,valid||(!args.size&&!location.hash),valid?layers:[])
 if(!valid&&(args.size||location.hash)){
  el('status').textContent='連結不在目錄內，未製圖。請重新選擇資料。'
  el('dataset').selectedIndex=-1;el('source').removeAttribute('href');for(const c of checks)c.disabled=true
  el('draw').disabled=el('copy').disabled=true
 }else if(!el("draw").disabled)draw()
 }
}catch(e){console.warn(e);el('status').textContent='無法讀取製圖目錄，請重新整理。'}
