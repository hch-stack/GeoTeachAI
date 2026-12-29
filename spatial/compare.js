const el=id=>document.getElementById(id), params=new URLSearchParams(location.search)
let py, last=0
async function read(url){
 const res=await fetch(url,{signal:AbortSignal.timeout(40000)})
 if(!res.ok)throw Error('資料暫時無法取得 '+res.status)
 return await res.text()
}
async function start(){
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 if(!window.loadPyodide)await new Promise((ok,fail)=>{
  const s=document.createElement('script');s.src=base+'pyodide.js';s.onload=ok;s.onerror=fail;document.head.append(s)
 })
 const p=await loadPyodide({indexURL:base})
 await Promise.all(['surface.py','world.py','layers.json','analyze.py','zones.py','compare32.py'].map(async f=>p.FS.writeFile(f,await read(f))))
 p.runPython('import json,compare32,surface,world')
 return p
}
async function run(e,out,detail,fn){
 e.preventDefault()
 const b=e.target.querySelector('button')
 b.disabled=true;out.textContent='正在載入 Python 與資料…';detail.textContent=''
 try{py??=start();await fn(await py)}
 catch(err){py=null;out.textContent=String(err).split('\n').filter(Boolean).pop()+'，請核對選項或稍後重試。'}
 finally{b.disabled=false}
}
const names=[],norm=s=>s.toLowerCase().replaceAll('台','臺').replace(/\s+/g,'')
function resolve(q){
 const key=norm(q)
 const hits=names.filter(n=>[n,...n.split(' '),n.split(' ').slice(1,-1).join(' ')].some(v=>v&&norm(v)===key))
 if(hits.length!==1)throw Error('請從建議中選取完整地名')
 return hits[0]
}
for(let i=1;i<=12;i++)el('period').add(new Option(i+' 月（2023–2025）',i))
for(const id of ['left','right','kind','period','lon','lat','layer'])if(params.has(id))el(id).value=params.get(id)
function sync(){
 const k=el('kind').value
 el('period').disabled=k==='quakes'
 el('period').options[0].disabled=k!=='rain'
 if(k!=='rain'&&!+el('period').value)el('period').value='1'
}
el('kind').onchange=sync;sync()
read('zones.json').then(s=>{
 names.push(...Object.keys(JSON.parse(s)))
 for(const n of names){const o=document.createElement('option');o.value=n;el('places').append(o)}
 el('areas').querySelector('button').disabled=false
}).catch(()=>el('summary').textContent='地名表載入失敗')
el('areas').onsubmit=e=>run(e,el('summary'),el('data'),async p=>{
 const left=resolve(el('left').value),right=resolve(el('right').value),kind=el('kind').value,period=+el('period').value
 for(const f of kind==='quakes'?['zones-data.json','quakes.geojson']:['month32.json']){
  if(!p.FS.analyzePath(f).exists)p.FS.writeFile(f,await read(f))
 }
 p.globals.set('args',JSON.stringify([left,right,kind,period]))
 const d=JSON.parse(p.runPython('json.dumps(compare32.compare(*json.loads(args)))'))
 el('summary').textContent=d.rows.map(r=>r.region+'　'+(d.years?d.years.map((y,i)=>y+' 年 '+(r.values[i]??'無資料')).join('　')+'（採用 '+r.used+'/'+r.total+' 站）':r.value+' 起')).join('\n')+'\n'+d.method
 el('data').textContent=JSON.stringify(d,null,2)
 history.replaceState(null,'','?'+new URLSearchParams({left,right,kind,period}))
})
el('coords').onsubmit=e=>run(e,el('pointout'),el('raw'),async p=>{
 const x=+el('lon').value,y=+el('lat').value,k=el('layer').value
 if(!(x>=-180&&x<180&&Math.abs(y)<90))throw Error('座標超出範圍')
 const output=[],raw={}
 for(const item of ['soil','rock','cover']){
  if(k!=='all'&&k!==item&&!(k==='both'&&item!=='cover'))continue
  if(item==='cover'){
   try{
    p.globals.set('xy',JSON.stringify([x,y]))
    const url=p.runPython('compare32.cover_url(*json.loads(xy))')
    const body=JSON.parse(await read(url))
    p.globals.set('coverBody',JSON.stringify([x,y,url,body]))
    raw.cover=JSON.parse(p.runPython('json.dumps(compare32.cover_result(*json.loads(coverBody)))'))
    output.push('2021 年土地覆蓋　'+raw.cover.label+'（代碼 '+raw.cover.code+'）')
   }catch(err){output.push('土地覆蓋無法確認　'+String(err).trim().split('\n').pop())}
   continue
  }
  const soil=item==='soil'
  const url=soil?'https://rest.isric.org/soilgrids/v2.0/properties/query?lon='+x+'&lat='+y+'&property=clay&property=sand&property=phh2o&property=soc&depth=0-5cm&depth=5-15cm&depth=15-30cm&value=mean':'https://macrostrat.org/api/v2/geologic_units/map?lat='+y+'&lng='+x
  try{
   if(soil&&Date.now()-last<13000)throw Error('請間隔 13 秒')
   if(soil)last=Date.now()
   const doc=JSON.parse(await read(url))
   p.globals.set('payload',JSON.stringify([x,y,url,soil?doc:doc.success]))
   const d=JSON.parse(p.runPython('json.dumps('+(soil?'surface.soil_result':'world.geology_result')+'(*json.loads(payload)))'))
   raw[item]=d
   if(soil){const s=d.properties;output.push('表土 0–5 cm　黏土 '+(s.clay[0]??'缺值')+' %　pH '+(s.phh2o[0]??'缺值'))}
   else for(const {properties:r} of d.features)output.push('岩性 '+(r.lithology||'未標示')+'　年代 '+(r.young_ma??'未知')+' 至 '+(r.old_ma??'未知')+' 百萬年前')
  }catch(err){output.push((soil?'土壤':'地質')+'無法確認　'+String(err).trim().split('\n').pop())}
 }
 el('pointout').textContent=x+'°, '+y+'°\n'+output.join('\n')
 el('raw').textContent=JSON.stringify(raw,null,2)
 history.replaceState(null,'','?'+new URLSearchParams({lon:x,lat:y,layer:k})+'#point')
})

const ids=['x1','y1','x2','y2','size']
for(const key of ids)if(params.has(key))el(key).value=params.get(key)
let downloads=[]
el('windows').onsubmit=e=>{
 for(const u of downloads)URL.revokeObjectURL(u)
 downloads=[]
 el('maps').replaceChildren()
 const values=ids.map(k=>Number(el(k).value))
 return run(e,el('progress'),el('maps'),async p=>{
  const [a,b,c,d,n]=values
  if(a===c&&b===d)throw Error('兩地中心相同')
  p.FS.writeFile('grid34.py',await read('grid34.py'))
  p.runPython('import grid34')
  const results=[]
  for(const xy of [[a,b],[c,d]]){
   const args=JSON.stringify([...xy,n])
   p.globals.set('gridArgs',args)
   const url=p.runPython('grid34.window(*json.loads(gridArgs))["url"]')
   const r=await fetch(url,{signal:AbortSignal.timeout(40000)})
   if(!r.ok)throw Error('該區無法取得格網')
   const bytes=new Uint8Array(await r.arrayBuffer())
   if(bytes.length>2*n*n+512)throw Error('資料大小異常')
   p.FS.writeFile('window.npy',bytes)
   results.push(JSON.parse(p.runPython('json.dumps(grid34.render(*json.loads(gridArgs),open("window.npy","rb").read()))')))
  }
  if(JSON.stringify(results[0].bbox)===JSON.stringify(results[1].bbox))throw Error('兩地對齊後相同')
  for(const [i,result] of results.entries()){
   const label=i?'乙地':'甲地',img=new Image()
   const {svg,...data}=result
   img.alt=label+'土地覆蓋圖';img.style.width='100%'
   const desc=document.createElement('p')
   desc.textContent=label+'　'+data.classes.filter(r=>r.code).map(r=>r.label+' '+r.percent+'%').join('、')+'。缺值 '+data.missing+' 格。'
   el('maps').append(desc,img)
   for(const [ext,content,mime] of [['svg',svg,'image/svg+xml'],['json',JSON.stringify(data,null,2),'application/json']]){
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([content],{type:mime}))
    downloads.push(link.href)
    link.download=label+'-WorldCover2021.'+ext
    if(ext==='svg')img.src=link.href
    link.textContent=ext==='svg'?'下載地圖　':'下載統計與來源'
    el('maps').append(link)
    if(ext==='svg')window.attachPrint?.(link,p,svg)
   }
  }
  el('progress').textContent='完成。比較各類有效格數占比，不能據此判定整座城市或推論成因。'
  history.replaceState(null,'','?'+new URLSearchParams(ids.map((k,i)=>[k,values[i]]))+'#land')
 })
}
