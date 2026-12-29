'use strict'
const $=id=>document.getElementById(id)
const labels={rain:'自動站月雨量',auto:'自動站單次觀測',soil:'土壤',rock:'岩性與地質年代',cover:'土地覆蓋',streams:'臺灣河網',stations:'臺灣測站',rivers:'全球主要河段',coasts:'概略海岸',climate:'世界氣候樣點',plates:'板塊邊界',quakes:'規模 6 以上地震',volcano:'重大噴發紀錄'}
const boxes=[[118,21,123,26.5],[-180,-90,180,90],[128,29,147,46],[-84,-57,-33,14],[160,-32,-160,0]]
const coords=['西界','南界','東界','北界'].map((name,i)=>{
  const a=i%2?90:180
  $('coords').insertAdjacentHTML('beforeend','<label>'+name+'<input type="number" step="any" required min="-'+a+'" max="'+a+'"></label>')
  return $('coords').lastChild.firstChild.nextSibling
})
for(const [key,title] of Object.entries(labels))$('layers').insertAdjacentHTML('beforeend','<label><input type="checkbox" id="'+key+'"> '+title+'</label>')
for(let m=1;m<=12;m++)$('month').add(new Option(m+' 月',m))
let zone=''
function show(){
 $('out35').hidden=true;$('status35').textContent=''
 $('soilDepth').hidden=!$('soil').checked
 $('radius').hidden=$('km').disabled=$('mode').value!=='near'&&!['river','overlay'].includes($('analysis').value)
 $('mo').hidden=!$('stations').checked&&!$('climate').checked&&!$('rain').checked
 $('result').hidden=true
 $('notice').textContent=''
}
function select(box,keys,base,mode,month,km,analysis='basic'){
 zone=''
 $('analysis').value=analysis
 coords.forEach((c,i)=>c.value=box[i]??'')
 for(const key in labels)$(key).checked=keys.includes(key)
 for(const [id,v] of Object.entries({base,mode,month,km}))$(id).value=v
 show()
}
$('preset').onchange=()=>{
 const i=$('preset').selectedIndex
 if(boxes[i])select(boxes[i],i?['coasts','quakes','plates']:['streams','stations'],i?'relief':'surface',i?'all':'ew',7,100)
}
$('preset').onchange()
const params=new URLSearchParams(location.search)
$('area35').onclick=run35
$('join35').checked=params.get('land')==='join'
$('land35').hidden=!!window.offline
if(params.has('land'))$('picker').open=false
$('depth').value=params.get('depth')??'0'
if(params.has('box')){
 $('preset').selectedIndex=5
 const keys=(params.get('layers')??'coasts').split(',').filter(Boolean)
 const box=params.get('box').split(',')
 select(box,keys,params.get('base')??'relief',params.get('mode')??'all',params.get('month')??7,params.get('km')??100,params.get('analysis')??'basic')
 if(!$('analysis').value||box.length!==4||keys.some(k=>!Object.hasOwn(labels,k))||!$('month').value||!$('base').value||!$('mode').value){
   $('notice').textContent='設定網址有誤，請重新選擇範例。'
   $('go').disabled=true
   $('preset').addEventListener('change',()=>{$('go').disabled=$('preset').selectedIndex===5})
 }
}
$('controls').oninput=e=>{if(coords.includes(e.target))$('preset').selectedIndex=5;show()}
async function read(file){
 if(window.offline)return Uint8Array.from(atob(window.offline[file]),c=>c.charCodeAt(0))
 const res=await fetch(file)
 if(!res.ok)throw Error(file)
 return new Uint8Array(await res.arrayBuffer())
}
let engine,meta,mapUrl
async function start(){
 const src='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 if(!window.loadPyodide)await new Promise((ok,fail)=>{
  const s=document.createElement('script');s.src=src+'pyodide.js';s.onload=ok;s.onerror=fail;document.head.append(s)
 })
 const py=await loadPyodide({indexURL:src})
 meta={}
 for(const file of ['layers.json','atlas.json','local.json','cross31.json','rain31.json','zones.py','fieldwork.py','explore.py']){
  const bytes=await read(file)
  py.FS.writeFile(file,bytes)
  if(file.endsWith('.json'))Object.assign(meta,JSON.parse(new TextDecoder().decode(bytes)))
 }
 py.runPython('from explore import render')
 return py
}
function table(rows){
 $('preview').replaceChildren()
 if(!rows.length)return
 const tbl=document.createElement('table')
 function row(cells){const tr=tbl.insertRow();cells.forEach(x=>tr.insertCell().textContent=x??'—')}
 row(['圖層','地名或事件','深度 cm','pH','黏土 %','砂 %','有機碳 g/kg','岩性','年輕端 Ma','古老端 Ma','覆蓋','分區','距河 km','環域','坡度 °','坡向 °','單次 °C','距中心 km','格網 m','站高 m','氣溫 °C','降水 mm／月','降水 mm／日','雨日','風速 m/s','規模','年份'])
 for(const r of rows.slice(0,30))row([labels[r.layer]||(r.layer==='ground'?'同址樣點':'樣點'),r.name||r.id,r.depth_cm,r.phh2o,r.clay,r.sand,r.soc,r.lithology,r.young_ma,r.old_ma,r.cover,r.group,r.river_km,r.in_buffer==null?null:r.in_buffer?'內':'外',r.slope_deg,r.aspect_deg,r.instant_c,r.center_km,r.grid_m,r.station_m,r.temp_c??r.氣溫_攝氏,r.monthly_mm??r.降水量_毫米,r.rain_mm_day,r.rain_days??r.雨日_天,r.風速_公尺每秒??r.wind_ms,r.mag,r.year||r.utc?.slice(0,4)||r.period])
 for(let j=tbl.rows[0].cells.length-1;j>=0;j--)if(Array.from(tbl.rows).slice(1).every(tr=>!tr.cells[j]||tr.cells[j].textContent==='—'))for(const tr of tbl.rows)if(tr.cells[j])tr.deleteCell(j)
 $('preview').append('向右滑動看更多欄位，顯示前 '+Math.min(rows.length,30)+' 筆。完整結果可下載。',tbl)
}
function save(url,name){const a=document.createElement('a');a.href=url;a.download=name;a.click()}
$('copy').hidden=!!window.offline
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(location.href);$('copy').textContent='已複製'}catch{$('notice').textContent=location.href}}
$('controls').onsubmit=async e=>{
 e.preventDefault()
 const layers=Object.keys(labels).filter(k=>$(k).checked)
 const q={zone,depth:+$('depth').value,analysis:$('analysis').value,box:coords.map(x=>+x.value),layers,base:$('base').value,mode:$('mode').value,month:+$('month').value,km:$('km').disabled?100:+$('km').value}
 const [w,s,east,n]=q.box
 if(layers.includes('rain')&&![9,10,11].includes(q.month)){$('notice').textContent='自動站月雨量只收錄 2026 年 9、10、11 月，請調整月份。';return}
 if(['slope','overlay'].includes(q.analysis)&&q.base==='none'){$('notice').textContent='請先選有高度的底圖。';return}
 if(['river','overlay'].includes(q.analysis)){
  if(!layers.includes('streams')&&!layers.includes('rivers')){$('notice').textContent='請勾選臺灣河網或全球主要河段。';return}
  const cap=layers.includes('streams')?100:500
  if(q.km>cap){$('notice').textContent='這組河線可查的半徑上限為 '+cap+' 公里。';return}
 }
 if(s>=n||w===east||(w===180&&east===-180)||(!layers.length&&q.base==='none')){
  $('notice').textContent='請確認北界高於南界，東西界不同，並至少選一層。';return
 }
 $('result').hidden=true
 $('controls').inert=true
 $('notice').textContent='正在載入 Python 與所選資料…'
 try{
  engine??=await start()
  if(zone)for(const f of ['zones.json','zones-data.json'])if(!engine.FS.analyzePath(f).exists)engine.FS.writeFile(f,await read(f))
  if(q.base==='detail')await tiles(q.box,engine)
  for(const k of [...layers,q.base].filter(k=>k!=='none'&&k!=='detail')){
   const file=meta[['rock','soil','cover'].includes(k)?'rock':k].file
   if(!engine.FS.analyzePath(file).exists)engine.FS.writeFile(file,await read(file))
  }
  engine.globals.set('query',JSON.stringify(q))
  const {svg,...data}=JSON.parse(engine.runPython('render(query)'))
  if(mapUrl)URL.revokeObjectURL(mapUrl)
  mapUrl=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}))
  $('map').src=mapUrl
  $('summary').textContent=data.summary.join('\n')
  $('links').replaceChildren()
  for(const v of Object.values(data.sources)){
   const p=document.createElement('p'),a=document.createElement('a')
   a.href=v.source[0];a.textContent=v.title;p.append(a,'　'+v.credit);$('links').append(p)
  }
  table(data.rows)
  $('save').onclick=()=>save(mapUrl,'GeoTeachAI.svg')
  window.attachPrint?.($('save'),engine,svg,'GeoTeachAI.svg')
  $('data').onclick=()=>{
   const url=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}))
   save(url,'GeoTeachAI.json');setTimeout(()=>URL.revokeObjectURL(url),30000)
  }
  if(!window.offline)history.replaceState(null,'','?'+new URLSearchParams(q))
  $('copy').textContent='複製設定網址'
  $('notice').textContent='分析完成'
  $('result').hidden=false
  $('result').scrollIntoView()
 }catch(err){console.error(err);$('notice').textContent=err.user||'分析未完成。請確認範圍與網路，重新載入後再試。'}
 finally{$('controls').inert=false}
}

// Mapzen Terrarium tiles. Keep downloads bounded and never silently replace failed tiles.
async function tiles([w,s,e,n],py){
 if(s< -85||n>85)throw {user:'分區地形限南北緯 85° 內。請改用全球地形。'}
 const span=e>w?e-w:e-w+360
 for(let zoom=12;zoom>=10;zoom--){
  const size=2**zoom
  const Y=y=>(1-Math.asinh(Math.tan(y*Math.PI/180))/Math.PI)*size/2
  const left=Math.floor((w+180)/360*size),top=Math.floor(Y(n))
  const nx=Math.ceil((w+180+span)/360*size)-left,ny=Math.ceil(Y(s))-top
  if(nx*ny>16)continue
  const width=nx*256,height=ny*256
  const a=new Int16Array(width*height),urls=[],inputs=[]
  const c=document.createElement('canvas');c.width=c.height=256
  const ctx=c.getContext('2d',{willReadFrequently:true})
  try{
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
    const url='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'+zoom+'/'+((left+i)%size)+'/'+(top+j)+'.png'
    $('notice').textContent='下載高程分區 '+(urls.length+1)+' / '+nx*ny
    const res=await fetch(url,{signal:AbortSignal.timeout(30000)})
    if(!res.ok)throw Error('tile')
    const img=await createImageBitmap(await res.blob(),{colorSpaceConversion:'none'})
    if(img.width!==256||img.height!==256)throw Error('size')
    ctx.clearRect(0,0,256,256);ctx.drawImage(img,0,0);img.close()
    const px=ctx.getImageData(0,0,256,256).data
    for(let t=0;t<65536;t++)a[(j*256+(t>>8))*width+i*256+t%256]=px[4*t+3]===255?Math.round(px[4*t]*256+px[4*t+1]+px[4*t+2]/256-32768):-32768
    urls.push(url);inputs.push(res.headers.get('x-amz-meta-x-imagery-sources'))
   }
  }catch{throw {user:'高程分區下載不完整，已停止分析。請重新連線或改選其他底圖。'}}
  py.FS.writeFile('heights.bin',new Uint8Array(a.buffer))
  py.FS.writeFile('tile-info.json',JSON.stringify({width,height,left:left*256,top:top*256,zoom,urls,inputs}))
  return
 }
 throw {user:'所需分區超過 16 塊。請縮小至約 1° 內，或改用全球底圖。'}
}

let places={},shore=[],view=boxes[1],anchor
const canvas=$('window'),ctx=canvas.getContext('2d')
const norm=s=>s.normalize('NFKC').replace(/\s+/g,'').toLowerCase().replaceAll('台','臺').replaceAll('印尼','印度尼西亞').replaceAll('台北市','臺北市')
function changeBox(b){
 zone=''
 coords.forEach((c,i)=>c.value=b[i])
 $('preset').selectedIndex=5
 show()
}
function draw(){
 ctx.clearRect(0,0,960,480)
 const [w,s,e,n]=view,span=e>w?e-w:e-w+360
 ctx.strokeStyle='#346961';ctx.lineWidth=1.4
 ctx.beginPath()
 for(const line of shore){
  let last
  for(const [x,y] of line){
   let u=((x-w+540-span/2)%360-180+span/2)/span*960,v=(n-y)/(n-s)*480
   if(last==null||Math.abs(last-u)>480)ctx.moveTo(u,v);else ctx.lineTo(u,v)
   last=u
  }
 }
 ctx.stroke()
}
function usePlace(name){
 const box=places[name]
 if(!box)return
 changeBox(box)
 zone=name==='全球'?'':name
 $('locate').value=name;$('matches').replaceChildren()
 $('hint').textContent='已選 '+name+(zone?'，依界線統計。':'，依矩形統計。')
 if($('base').value==='surface'&&!isTW(box))$('base').value='relief'
 view=box;draw()
}
const isTW=([w,s,e,n])=>w>=114&&e<=125&&w<e&&s>=10&&n<=27
$('locate').oninput=()=>{
 const key=norm($('locate').value).replace('中國','中華人民共和國')
 $('matches').replaceChildren()
 if(!key)return
 const names=Object.keys(places).filter(k=>norm(k).includes(key)).sort((a,b)=>Number(b.split(" ").some(t=>norm(t)===key))-Number(a.split(" ").some(t=>norm(t)===key))||a.length-b.length)
 $('hint').textContent=names.length?'請選擇地名':'沒有相符地名，可改用地圖框選。'
 for(const name of names.slice(0,12)){
  const b=document.createElement('button');b.type='button';b.textContent=name;b.onclick=()=>usePlace(name);$('matches').append(b)
 }
}
$('locate').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();if($('matches').children.length===1)$('matches').firstChild.click()}}
$('resetMap').onclick=()=>{view=boxes[1];draw()}
$('zoomMap').onclick=()=>{const b=coords.map(c=>+c.value);if(b[0]!==b[2]&&b[3]>b[1]){view=b;draw()}}
function pixel(e){const b=canvas.getBoundingClientRect();return [Math.min(960,Math.max(0,(e.clientX-b.left)*960/b.width)),Math.min(480,Math.max(0,(e.clientY-b.top)*480/b.height))]}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);anchor=pixel(e)}
canvas.onpointercancel=()=>{anchor=null;draw()}
canvas.onpointermove=e=>{
 if(!anchor)return
 draw()
 const [x,y]=pixel(e)
 ctx.fillStyle='#b66e263c';ctx.fillRect(...anchor,x-anchor[0],y-anchor[1])
 ctx.strokeStyle='#9e470b';ctx.strokeRect(...anchor,x-anchor[0],y-anchor[1])
}
canvas.onpointerup=e=>{
 if(!anchor)return
 const [a,b]=anchor,[x,y]=pixel(e),[w,s,east,n]=view
 anchor=null
 if(Math.abs(a-x)<4||Math.abs(b-y)<4)return
 const lon=i=>{const l=w+i/960*(east>w?east-w:east-w+360);return l>180?l-360:l}
 const lat=i=>n-i/480*(n-s)
 const box=[lon(Math.min(a,x)),lat(Math.max(b,y)),lon(Math.max(a,x)),lat(Math.min(b,y))].map(v=>+v.toFixed(6))
 changeBox(box)
 $('locate').value='';$('hint').textContent='已更新框選範圍。'
 if(!isTW(box)&&$('base').value==='surface')$('base').value='relief'
}
function recommend(){
 show()
 let text=norm($('question').value).replaceAll('中國','中華人民共和國')
 const why=$('why')
 if(!text){why.textContent='請先寫下研究地點和想比較的現象。';return}
 const matches=[]
 let rest=text
 for(const name of Object.keys(places).sort((a,b)=>b.split(' ')[0].length-a.split(' ')[0].length)){
  const a=name.split(' ')[0],key=norm(a)
  if(key.length>=2&&rest.includes(key)){matches.push({name,a});rest=rest.replaceAll(key,'')}
 }
 if(!matches.length&&recommend35(text,[],why))return
 if(!matches.length){why.textContent='請先選定地名或框選，並手動選擇適合的圖層。';return}
 matches.sort((a,b)=>text.indexOf(norm(a.a))-text.indexOf(norm(b.a)))
 const {name,a}=matches[0],box=places[name],tw=isTW(box)
 const areas=matches.filter(r=>!(r.a==='臺灣'&&matches.length>1&&matches.every(m=>isTW(places[m.name]))))
 if(areas.length===1&&/^[^市縣]{2}[市縣].+[區鄉鎮市]$/.test(areas[0].name)){
  const prefix=areas[0].name.slice(0,3)
  for(const name of Object.keys(places)){
   if(name!==areas[0].name&&name.startsWith(prefix)&&name.length>4&&rest.includes(name.slice(3))){
    areas.push({name,a:name});rest=rest.replace(name.slice(3),'')
   }
  }
 }
 if(recommend35(rest,areas,why))return
 const kinds=[['quakes',/地震|震央/],['temperature',/氣溫|均溫/],['wind',/風速/],['rain',/雨量|降水量/]].filter(r=>r[1].test(rest))
 if(areas.length===2&&kinds.length===1&&/預報|最新|現在|明天|即時|今天|每小時/.test(rest)){why.textContent='本頁僅提供歷史資料，不能推算即時或未來天氣。';return}
 if(areas.length===2&&kinds.length===1&&!/雨日|風向|逐日|風險|原因|造成|為什麼/.test(rest)){
  const kind=kinds[0][0],period=Number(rest.match(/(\d{1,2})月/)?.[1]||0)
  const weather=areas.every(r=>/市$|縣$/.test(r.a)&&r.a.length===3)
  const years=Array.from(rest.matchAll(/(?:19|20)\d{2}/g),m=>Number(m[0]))
  if(years.some(y=>kind==='quakes'?y<2020||y>2024:y<2023||y>(period?2025:2024))||(/\d月/.test(rest)&&!period)){why.textContent='指定時間不在可比較範圍。';return}
  if((kind==='quakes'||weather)&&period<=12){
   const link=document.createElement('a')
   link.href='compare.html?'+new URLSearchParams({left:areas[0].name,right:areas[1].name,kind,period})
   link.textContent='比較 '+areas.map(r=>r.a).join(' 和 ')
   why.textContent=kind==='quakes'?'限 2020–2024 年規模 6 以上區內震央。':'雨量全年限 2023–2024，各月限 2023–2025，均溫與風速請選月份。'
   why.append(link);return
  }
 }
 if(areas.length>1){why.textContent='請選兩個地區和一個指標，例如臺北市與臺中市年雨量。';return}
 text=rest
 const useRain=tw&&/自動站|自動氣象站/.test(text)&&/降水|雨量|雨日/.test(text)
 if(useRain)text=text.replace('2026年','')
 if(/逐年|歷年|機場|(?:19|20)\d{2}年|年雨量|年降水/.test(text)){why.textContent='本頁無法依指定年份篩選，請查逐年觀測來源。';return}
 const slope=/坡|地勢|地形/.test(text),water=/河|溪|水系/.test(text)
 const analysis=slope&&water?'overlay':slope?'slope':water?'river':'basic'
 const keys=[]
 if(water)keys.push(tw?'streams':'rivers')
 if(/地震|震央/.test(text))keys.push('quakes')
 if(/火山|噴發/.test(text))keys.push('volcano')
 if(/板塊|地震|火山/.test(text))keys.push('plates')
 if(useRain)keys.push('rain')
 else if(/自動站|自動氣象站/.test(text)&&tw)keys.push('auto')
 if(/土壤|黏土/.test(text))keys.push('soil')
 if(/岩性|岩石|地質/.test(text))keys.push('rock')
 if(/覆蓋/.test(text))keys.push('cover')
 if(!useRain&&!keys.includes('auto')&&/測站|氣溫|降水|雨量|氣候|風速/.test(text))keys.push(tw?'stations':'climate')
 if(/即時|現在|今天|預測|明天|最新/.test(text)||(!tw&&/自動站|逐年|機場/.test(text))){why.textContent='現有資料無法支援此時段或地點，請改查官方資料。';return}
 if(!keys.length&&!slope&&!/海拔|高程/.test(text)){why.textContent='沒有合適的圖層組合，請自行選擇或先查資料目錄。';return}
 if(!tw&&!water)keys.push('coasts')
 const month=+(text.match(/(\d+)\s*月/)?.[1]||(useRain?9:7))
 const km=+(text.match(/(\d+(?:\.\d+)?)\s*(?:公里|km)/)?.[1]||(tw?1:50))
 if(useRain&&![9,10,11].includes(month)){why.textContent='僅收錄 2026 年 9 至 11 月的自動站月雨量。';return}
 if(month<1||month>12||km<=0||km>(water?(tw?100:500):20100)){why.textContent='月份或距離超出可分析範圍。';return}
 const mode=/東西|東半|西半/.test(text)?'ew':/南北|北半|南半/.test(text)?'ns':/中心/.test(text)&&!water?'near':'all'
 const base=tw?'surface':'relief'
 select(box,keys,base,mode,month,km,analysis)
 zone=name==='全球'?'':name
 $('preset').selectedIndex=5
 $('go').disabled=false
 $('locate').value=name
 $('hint').textContent='已選 '+name+(zone?'，依界線統計。':'，依矩形統計。')
 view=box;draw()
 const url=new URL(location.href)
 url.search=new URLSearchParams({zone,box,base,layers:keys,month,mode,km,analysis})
 why.textContent='建議用「'+$('analysis').selectedOptions[0].text+'」研究'+a+'。'+(useRain?'採用 2026 年 '+month+' 月站點觀測。':'')+(water?'以 '+km+' 公里分組。':'')+(slope&&!tw?'全球底圖很粗，研究局部坡面請縮小範圍並改用分區高程。':'')+'請核對資料期間和範圍後按「開始分析」。'
 if(!window.offline){const link=document.createElement('a');link.href=url.href;link.textContent='開啟這組設定';why.append(link)}
}
$('advise').onclick=recommend
$('question').onkeydown=e=>{if(e.key==='Enter')recommend()}
$('preset').addEventListener('change',()=>{$('locate').value='';$('hint').textContent='';$('why').textContent=''})
$('controls').addEventListener('input',e=>{if(coords.includes(e.target)){zone='';$('locate').value='';$('hint').textContent=''}})
async function init(){
 const parsed=async file=>JSON.parse(new TextDecoder().decode(await read(file)))
 places={...await parsed('zones.json'),'全球':boxes[1]}
 if(params.get('zone')){
  const name=params.get('zone')
  if(!Object.hasOwn(places,name)||name==='全球'||!params.has('box')){
   $('go').disabled=true;$('notice').textContent='區域設定無效，請重新選擇範例。'
   $('preset').addEventListener('change',()=>{$('go').disabled=$('preset').selectedIndex===5})
  }else{
   zone=name;coords.forEach((c,i)=>c.value=places[name][i])
   $('locate').value=name;$('hint').textContent='依 '+name+' 界線統計。'
  }
 }
 if(params.has('ask')&&!params.has('box')){$('question').value=params.get('ask');recommend()}
 const data=await parsed('coasts.geojson')
 shore=data.features.flatMap(({geometry:g})=>g.type==='LineString'?[g.coordinates]:g.coordinates)
 shore.push(...await parsed('locator.json'))
 draw()
}
if(params.get('zone'))$('go').disabled=true
init().then(()=>{if(zone&&params.has('zone')&&$('notice').textContent==='')$('go').disabled=false}).catch(()=>{$('hint').textContent='地名或底圖暫時無法載入，請輸入座標。'})
