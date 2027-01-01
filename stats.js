import {namesFor,chineseRequest,blankRequest} from './map-request.js?v=14'
let localAreas,zh,lookupZH,bySlug
const el=id=>document.getElementById(id)
const compact=matchMedia('(max-width: 800px)')
const settings=document.createElement('details')
const settingsTitle=document.createElement('summary')
settingsTitle.textContent='製圖設定'
settings.id='mapOptions'
settings.open=!compact.matches
const filters=el('kind').closest('.filters')
filters.before(settings)
settings.append(settingsTitle,filters,el('focusLabel'),el('extras'),el('legend'))
const previewPane=document.createElement('div')
previewPane.className='map-preview'
el('status').before(previewPane)
previewPane.append(el('done'),el('status'))
compact.addEventListener('change',()=>{settings.open=!compact.matches||el('done').hidden})
const hints={
 terrain:'顏色呈現高程分級，零公尺不能當作精確海岸。',cover:'類別格數僅限樣區。',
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
 const [py,code,extra]=await Promise.all([window.loadPyodide({indexURL:base}),load('chart.py?v=16',true),load('stat_plot.py?v=16',true)])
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
const layerWords={氣象署測站:'weather',測站:'weather',氣象站:'weather',主要河川:'rivers',臺鐵站點:'rail',城鎮:'places',選錄城鎮:'places',河川:'rivers',河流:'rivers',主要河段:'rivers',補充河段:'streams',緯線:'latitude',參考緯線:'latitude',城市:'cities',選錄城市:'cities',臺鐵車站:'rail',臺鐵站:'rail'}
function layerCode(s){
 const word=s.trim().replaceAll('台','臺')
 return Object.hasOwn(layerWords,word)?layerWords[word]:word
}
const checks=Array.from(el('extras').querySelectorAll('input'))
const baseCounty=r=>r.county||(r.engine==='local'&&r.geo==='town'?'臺中市':'')
function districtNames(r){
 if(r.geo!=='town')return []
 const parent=baseCounty(r)
 return Object.keys(localAreas).filter(n=>n.startsWith(parent))
}
function focusChoices(r){
 const towns=districtNames(r)
 return new Map([['','完整範圍'],...(!baseCounty(r)?[...new Set(towns.map(n=>n.slice(0,3)))].map(n=>[n,n+'各鄉鎮市區']):[]),...towns.map(n=>[n,n])])
}
function allowed(r,focus=''){
 if(r.geo==='town'&&(baseCounty(r)||focus)){
  const keys=new Set(districtNames(r).filter(n=>n===focus||n.startsWith(focus)).flatMap(n=>Object.keys(localAreas[n])))
  return [...keys]
 }
 if(r.engine)return r.layers
 if(r.kind==='contour')return []
 return r.geo==='world'?['rivers','latitude','cities']:['rivers','latitude','rail','streams','places','weather']
}
function configure(entry,updateURL=true,requested=null,locationName=''){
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
 const choicesFocus=focusChoices(r)
 const focus=choose('focus',choicesFocus,entry?locationName:(el('focus').value||''))
 el('focusLabel').hidden=r.geo!=='town'
 const available=allowed(r,focus)
 const layers=requested??checks.filter(c=>c.checked&&available.includes(c.value)).map(c=>c.value)
 const invalid=layers.length!==new Set(layers).size||layers.some(k=>!available.includes(k))
 for(const c of checks){
  c.disabled=c.parentNode.hidden=!available.includes(c.value)
  c.checked=layers.includes(c.value)
 }
 el('support').textContent=available.length?(r.engine==='points'?'限本圖可見範圍內的選錄地物。':r.geo==='world'?'緯線選錄赤道、南北緯 23.5°、45°、65°。城市為選錄參考點。':'緯線為北緯 23.5°。選錄河段非完整河網。城鎮點位只供定位。測站為 2026 年 9 至 11 月資料中的位置。臺鐵站點未列觀測日期，不能視為當年路網。'):(r.geo==='town'?'這個範圍沒有可用的選錄圖層，不代表當地沒有這些地物。':'這張圖僅支援原始底圖。')
 selected={...r,layers,focus,url:location.origin+location.pathname+'?map='+encodeURIComponent(slug)+(focus?'&範圍='+encodeURIComponent(focus):'')+(layers.length?'&layers='+layers.join(','):'')}
 if(invalid||(entry&&!choicesFocus.has(locationName))){
  el('moreMaps').removeAttribute('href');el('source').removeAttribute('href')
  el('status').textContent='圖層重複或不適用於所選範圍，也可能是地區沒有選錄資料。請重新選擇圖層或資料。'
  el('draw').disabled=el('copy').disabled=true
  return
 }
 if(updateURL)history.replaceState(null,'',selected.url)
 el('source').href=r.source
 el('moreMaps').href='studio/mix-'+r.id+'.html'
 el('legend').textContent=hints[kind]+' '+(r.limit||'')
 el('draw').disabled=el('copy').disabled=false
 el('status').textContent='已選好「'+(focus?focus+' · ':'')+r.title+'」。'
}
async function draw(){
 const ticket=++version,r=selected
 el('done').hidden=true
 el('draw').disabled=true
 el('status').textContent='瀏覽器正在用 Python 製圖，首次載入需要一些時間…'
 try{
  const [py,data,geo,groups,overlay]=await Promise.all([
   runtime??=python().catch(e=>{runtime=null;throw Object.assign(Error('Pyodide'),{runtime:true,cause:e})}),
   load(r.engine?r.dataPath:r.box?'spatial/relief.json':'api/'+r.id+'.json'),
   r.geo?load('geo/'+r.geo+'.json'):[],!r.engine&&r.region?load('geo/continents.json'):null,
   r.layers.length?load('overlay-'+(r.geo==='world'?'world':'tw')+'.json?v=13'):null])
  if(ticket!==version)return
  if(overlay&&r.geo==='town')overlay.local=localAreas
  const shapes=groups?geo.filter(g=>groups[g[0]]===r.region):geo
  if(r.engine){
   if(!['regions','points','local','surface','market'].includes(r.engine))throw Error('未知的製圖模式')
   const src=await load('studio_'+r.engine+'.py?v=13',true)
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
  el('preview').alt=(r.focus||'')+r.title
  el('preview').src=el('download').href=blob
  el('download').download=r.id+'-'+r.year+'-'+(r.focus||r.area)+'-'+r.kind+'.svg'
  window.attachPrint?.(el('download'),py,svg)
  el('values').replaceChildren()
  for(const row of table){const tr=el('values').insertRow();for(const value of row)tr.insertCell().textContent=value}
  el('credit').textContent=r.credit
  el('note').textContent=note
  el('status').textContent='已完成 · '+table.length+(r.engine==='surface'?' 個圖例類別':r.box?' 個等值線高度':' 筆資料')+'。'+note
  el('done').hidden=false
  if(compact.matches)settings.open=false
  if(el('preview').getBoundingClientRect().top<0)el('preview').scrollIntoView({block:'start'})
 }catch(e){
  console.warn(e)
  if(ticket!==version)return
  if(e.runtime){
   el('status').textContent='無法載入瀏覽器製圖工具 Pyodide。請確認網路允許 cdn.jsdelivr.net 再試。也可以先'
   for(const [href,label] of [[r.source,'查閱資料來源'],['official/','下載官方 CSV'],['C49.svg','查看臺中市範例圖']]){
    const link=document.createElement('a')
    link.href=href;link.textContent=label
    el('status').append(' ',link)
   }
   return
  }
  el('status').textContent=r.focus?'這個區域可能沒有對應數值或資料未載入，已停止製圖。請核對資料表或改選完整範圍。':'資料或 Python 無法載入或配對，已停止製圖。請查來源或重新連線。'
 }finally{if(ticket===version)el('draw').disabled=false}
}
el('draw').onclick=draw
el('zoom').onclick=()=>{el('zoom').textContent=el('result').classList.toggle('large')?'顯示全圖':'放大地圖'}
el('copy').onclick=async()=>{
 const original=selected.url,u=new URL(original)
 const readable=v=>v.replace(/[?#&%+\s]/g,c=>encodeURIComponent(c))
 const names={rivers:'河川',weather:'氣象署測站',streams:'補充河段',latitude:'緯線',cities:'城市',places:'城鎮',rail:'臺鐵車站'}
 const url=u.origin+u.pathname+'?製圖='+readable(bySlug.get(u.searchParams.get('map')))+(selected.focus?'&範圍='+readable(selected.focus):'')+(selected.layers.length?'&圖層='+selected.layers.map(k=>names[k]).join('、'):'')
 try{await navigator.clipboard.writeText(url);if(selected.url===original)el('copy').textContent='已複製連結'}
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
// Resolve only a single named county, registration year and licensed metric.
// Never silently substitute a different chart type, year or spatial scope.
function countyRequest(query,areas){
 if(query.length>160)return
 // Optional card hints are constraints. Never let them override the year or subject.
 const input=query.normalize('NFKC').replaceAll('台','臺').replaceAll('佔','占')
   .replace(/\s/g,'').replace(/[。.]$/,'').replace(/分[層級]設色圖/,'分層設色圖')
 const hint=/^(?:請)?(?:使用|利用|用)((?:AGE|TWA)\d{4})(?:的)?(?:資料卡|資料|數據)?(?:,|來)?/i.exec(input)
 const [raw,...clauses]=input.slice(hint?.[0].length||0)
   .replace(/^(?:請)?(?:畫出|畫|繪製|製作)(?:一張)?/,'').split(',')
 const match=/^(?:(20(?:1[89]|2[0-5]))年(底)?)?([一-龥]{2}[市縣])(?:(?:各|([1-9]\d?)個?)?(?:行政區|區|鄉鎮市區|鄉鎮市|鄉鎮))?(?:(20(?:1[89]|2[0-5]))年(底)?)?(?:的|之)?(.+?)(?:(?:的|之)?(分層設色圖|分級符號圖|地圖|分布圖))?$/.exec(raw)
 if(!match||!!match[1]===!!match[5])return
 const [,first,end,county,units,last,yearEnd,field,style]=match
 const count=Object.keys(areas).filter(n=>n.slice(0,3)===county).length
 if(!count||units&&+units!==count)return
 // The existing county map already includes its own perimeter and township lines.
 // Do not consume any other layer, named area, classification or labelling request.
 const inner=county.endsWith('縣')?'縣內':'市內'
 const border=new RegExp('^(?:只|僅)(?:顯示|保留)'+county+'(?:行政區)?界(?:線)?(?:及|與|和|、)(?:'+inner+'|'+county+')(?:各)?(?:鄉鎮市區|鄉鎮市|行政區|區)界(?:線)?$')
 const scope=new RegExp('^(?:只|僅)(?:顯示|保留)'+county+'(?:各區|各行政區|各鄉鎮市區|各鄉鎮市)?$')
 if(clauses.some(c=>!scope.test(c)&&!border.test(c)&&!/^不顯示其他縣市(?:的資料)?$/.test(c)))return
 const metrics=[
   [/^出生(?:登記)?(?:人數|數)?$/,'births'],[/^死亡(?:登記)?(?:人數|數)?$/,'deaths'],
   [/^遷入(?:登記)?(?:人數|數)?$/,'move_in'],[/^遷出(?:登記)?(?:人數|數)?$/,'move_out'],
   [/^淨遷移(?:人數|數)?$/,'net_moves'],[/^自然增減(?:人數|數)?$/,'natural_change'],
   [/^扶養比$/,'dependency_ratio'],[/^(?:年底)?(?:戶籍)?總人口(?:數)?$/,'population'],
   [/^(?:高齡|老年|65歲以上)人口(?:占總人口比例|占比|比例|比率)$/,'senior_pct'],
   [/^(?:高齡|老年|65歲以上)(?:人口(?:人數|數)?|人數)$/,'age65'],
   [/^0(?:至|[-–~])14歲人口(?:人數|數)?$/,'age0_14'],
   [/^15(?:至|[-–~])64歲人口(?:人數|數)?$/,'age15_64']
 ]
 const metric=metrics.find(([pattern])=>pattern.test(field))?.[1]
 if(!metric)return
 const annual=['births','deaths','move_in','move_out','net_moves','natural_change'].includes(metric)
 if(annual&&(end||yearEnd))return
 const year=first||last,id=(annual?'TWA':'AGE')+year
 if(hint&&hint[1].toUpperCase()!==id)return
 const kind=['net_moves','natural_change','dependency_ratio','senior_pct'].includes(metric)?'分層設色圖':'分級符號圖'
 const href='core.html?'+new URLSearchParams({id,plot:metric,county})
 const mismatch=['分層設色圖','分級符號圖'].includes(style)&&style!==kind
 return {href,mismatch,label:year+' 年'+county+' '+field+' · '+kind}
}
try{
 ;[catalog,index]=await Promise.all([load('api/stat-all.json'),load('api/stat-maps.json')])
 const [extras,localPack,zhIndex]=await Promise.all([load('studio/extra.json?v=13'),load('local-layers.json?v=13'),load('studio/zh.json')])
 localAreas=localPack.areas;zh=zhIndex;lookupZH=namesFor(zh);bySlug=new Map(Object.entries(zh).map(([k,v])=>[v,k]))
 for(const rows of Object.values(extras))for(const r of rows)catalog[r.slug]=r
 for(const [k,label] of Object.entries({terrain:'地形分層設色圖',cover:'土地覆蓋類別圖',point:'位置圖 · 找樣點或車站',extent:'範圍圖 · 看資料涵蓋區域',route:'剖面路線圖 · 找取樣位置',proportional:'比例符號圖 · 看總量'})){
  index.kinds[k]=label
  el('kind').add(new Option(label,k))
 }
 const lookup=el('lookup'),matches=el('matches')
 lookup.oninput=()=>{
  matches.replaceChildren()
  const normalize=v=>v.toLowerCase().replaceAll('台','臺').replaceAll('世界','全球').replaceAll('站點','車站').replaceAll('各鄉鎮','鄉鎮').replaceAll('犯罪率','刑案發生率').replaceAll('稻米','水稻').replaceAll('雨量','降水量').replaceAll('年降水量','降水量').replaceAll('各國','').replaceAll('各縣市','縣市').replaceAll('地表高程','高程').replace(/(\d{4})年底?/g,'$1')
  const parts=normalize(lookup.value).split(/(?:請幫我畫|請畫|畫出|疊上|加上|搭配|配上|以及|[和與](?=臺鐵|城市|河流|河川|補充河段|緯線)|的|[，、＋+,。\s]+)/).filter(Boolean)
  if(!parts.length)return
  const requested=parts.length===1?[]:[...new Set(parts.map(layerCode).filter(v=>checks.some(c=>c.value===v)))]
  const tokens=parts.filter(t=>!requested.includes(layerCode(t))).flatMap(t=>t.split(/(\d{4}|臺灣|縣市|鄉鎮|非洲|南美洲|北美洲|大洋洲|亞洲|歐洲|全球|分層設色圖|分級符號圖|點子圖|等值線圖)/)).filter(Boolean)
  const selection=r=>requested.map(k=>k==='cities'&&allowed(r).includes('places')?'places':k)
  const found=Object.values(catalog).filter(r=>{
   const text=normalize([r.id,r.engine==='surface'?'':r.label,r.region?r.title.replace('世界各經濟體',''):r.title,r.year,index.areas[r.area]||r.county||r.area,index.kinds[r.kind],r.geo==='county'?'臺灣縣市':r.geo==='town'&&!r.county&&allowed(r).length?'臺灣鄉鎮':''].join(' '))
   return tokens.every(t=>text.includes(t))&&selection(r).every(t=>allowed(r).includes(t))&&new Set(selection(r)).size===requested.length
  })
  found.sort((a,b)=>Number(a.kind!=='terrain')-Number(b.kind!=='terrain'))
  const overlayText=checks.filter(c=>(found.length?selection(found[0]):requested).includes(c.value)).map(c=>c.parentNode.textContent).join('、')
  matches.textContent=found.length?'共 '+found.length+' 組'+(overlayText?'，將加上'+overlayText:'')+'。點選後再按製圖。'+(found.length>6?'僅列前六組，可再輸入年份縮小範圍。':''):'找不到符合的地圖，請改用其他關鍵字。'
  for(const r of found.slice(0,6)){
   const btn=document.createElement('button')
   btn.type='button'
   btn.textContent=[r.id,r.title,index.areas[r.area]||r.county||r.area,index.kinds[r.kind]].join(' · ')
   btn.onclick=()=>{el('kind').value=r.kind;configure(r,true,selection(r));matches.replaceChildren();lookup.value='';el('draw').focus()}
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
    const {key,layers,valid,focus}=parseMap(u)
    if(!valid)throw Error()
    const r=catalog[key]
    if(!focusChoices(r).has(focus)||layers.some(k=>!allowed(r,focus).includes(k))||layers.length!==new Set(layers).size)throw Error()
    const names=layers.map(k=>checks.find(c=>c.value===k).parentNode.textContent)
    result.textContent=[(focus?focus+' · ':'')+r.title,index.areas[r.area]||r.county||r.area,index.kinds[r.kind],names.join('、')||'無附加圖層','請核對是否符合你的需求。'].join(' · ')
    verified.href='studio.html?map='+encodeURIComponent(key)+(focus?'&範圍='+encodeURIComponent(focus):'')+(layers.length?'&layers='+layers.join(','):'')
    verified.hidden=false
   }catch{result.textContent='無法確認這組網址。請檢查網站、圖號與適用圖層，或從下方選擇資料。'}
  }
 }
 const incoming=new URLSearchParams(location.search)
 if(incoming.size===1&&incoming.has('需求')&&!location.hash){
  const blank=blankRequest(incoming.get('需求'))
  if(blank)location.replace(blank)
 }
 const {args,key,layers,valid,focus}=parseMap(location)
 if(!valid&&args.size===1&&args.has('製圖')&&!location.hash){
  const label=args.get('製圖').trim().replaceAll('台','臺').replace(/^(?:請)?(?:畫出|畫|繪製|製作)(?:一張)?/,'')
  if(/^\d{4}年(?:全球|臺灣縣市|臺灣鄉鎮市區)/.test(label)){
   try{
    const {series}=await load('official/finder.json')
    if(series.some(s=>s.years.some(y=>y+'年'+s.label===label)))location.replace('./?官方='+encodeURIComponent(label)+'#map')
   }catch{ /* Keep the ordinary search available offline. */ }
  }
 }
 if(!valid&&args.has('製圖')&&args.has('圖層')&&args.size===2&&!location.hash){
  const areas={'世界':'world','全球':'world','東亞':'east','東南亞':'sea','南亞':'south','臺灣本島':'tw','非洲':'africa','歐洲':'europe','南美洲':'sa','北美洲':'na','澳洲與紐西蘭':'oceania'}
  const kinds={'國界':'borders','縣市界':'borders','海岸線':'coast','海岸':'coast','赤道':'equator','河川':'rivers','河流':'rivers','經緯線':'grid','北回歸線':'tropic'}
  const match=/^(.+?)空白(?:地圖|底圖)$/.exec(args.get('製圖').replaceAll('台','臺'))
  const region=match&&areas[match[1]]
  const words=args.get('圖層').split(/[,，、和與]/)
  const ls=words.map(w=>kinds[w])
  if(typeof region==='string'&&ls.every(k=>typeof k==='string')&&new Set(ls).size===ls.length&&
    !words.includes(region==='tw'?'國界':'縣市界')&&
    ls.every(k=>region==='tw'?!['equator','grid'].includes(k):k!=='tropic')){
    location.replace('blank.html?region='+region+'&mode=blank&layers='+ls.join(','))
  }
 }
 function parseMap(url){
 const args=new URLSearchParams(url.search)
 for(const tag of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'])args.delete(tag)
 if(args.size===1&&args.has('需求')){
  args.set('製圖',args.get('需求'));args.delete('需求')
 }
 const chinese=args.has('製圖')
 let ok=!chinese||chineseRequest(args,zh,lookupZH,catalog)
 // Only substitute a single exact township. Never assign a county value to a town.
 if(!ok&&chinese&&args.size===1){
  const text=args.get('製圖').replaceAll('台','臺')
  const towns=Object.keys(localAreas).filter(n=>text.includes(n))
  if(towns.length===1){
   const temp=new URLSearchParams([['製圖',text.replace(towns[0],'臺灣鄉鎮')]])
   if(chineseRequest(temp,zh,lookupZH,catalog)&&catalog[temp.get('map')]?.geo==='town'&&!baseCounty(catalog[temp.get('map')])){
    args.delete('製圖')
    for(const [k,v] of temp)args.set(k,v)
    args.set('範圍',towns[0]);ok=true
   }
  }
 }
 const key=args.get('map'),focus=(args.get('範圍')||'').trim().replaceAll('台','臺')
 const layers=args.has('layers')?args.get('layers').split(/[,，、]/).map(layerCode):[]
 const valid=ok&&args.size===1+Number(args.has('layers'))+Number(!!focus)&&args.getAll('map').length===1&&args.has('範圍')===!!focus&&Object.hasOwn(catalog,key)&&!url.hash
 if(valid&&chinese&&['county','town'].includes(catalog[key].geo))for(let i=0;i<layers.length;i++){
  if(layers[i]==='cities')layers[i]='places'
  if(layers[i]==='北回歸線')layers[i]='latitude'
 }
 return {args,key,layers,valid,focus}
 }
 el('focus').onchange=()=>configure()
 for(const c of checks)c.onchange=()=>configure()
 if(!valid&&!location.hash&&args.size===1&&args.has('map')&&await worldChart(key)){
  el('status').textContent='已核對世界銀行指標與年份，正在開啟全球地圖。'
 }else{
 el('kind').disabled=false
 for(const id of ['kind','dataset','area','metric'])el(id).onchange=()=>configure()
 const r=catalog[valid?key:'C08-2025-rate-shade-county']
 el('kind').value=r.kind
 configure(r,valid||(!args.size&&!location.hash),valid?layers:[],valid?focus:'')
 if(!valid&&(args.size||location.hash)){
  settings.open=true
  const q=!location.hash&&args.size===1&&(args.get('q')||args.get('製圖'))?.trim()
  if(q&&q.length<=160){
   lookup.value=q
   lookup.oninput()
   el('status').textContent='請先從搜尋結果選一張圖，確認年份與圖層。'
  }else el('status').textContent='連結不在目錄內，未製圖。請重新選擇資料。'
  const local=q&&countyRequest(q,localAreas)
  if(local){
   const link=document.createElement('a')
   link.className='btn'
   link.href=local.href
   link.textContent=local.label
   matches.replaceChildren(link)
   el('status').textContent=local.mismatch?'指定的圖種與這項指標不符，請確認後選擇建議的製圖方式。':'正在開啟指定縣市的地圖。'
   if(!local.mismatch)location.replace(local.href)
  }
  if(q && /氣象站|測站/.test(q)){
   const guide=document.createElement('a')
   guide.href='geo/coordinates.html'
   guide.textContent='查測站與界線座標'
   el('status').textContent='未找到完全相符的測站地圖，尚未製圖。'
   el('status').append(guide)
  }
  el('dataset').selectedIndex=-1;el('source').removeAttribute('href');el('moreMaps').removeAttribute('href');for(const c of checks)c.disabled=true
  el('draw').disabled=el('copy').disabled=true
 }else if(!el("draw").disabled)draw()
 }
}catch(e){console.warn(e);el('status').textContent='無法讀取製圖目錄，請重新整理。'}
