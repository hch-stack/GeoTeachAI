// Closed vocabulary for shareable requests. Natural language outside these patterns stays with the calling AI.
const MapComposer=(()=>{
 const layers=['等高線','河川','板塊界線','國界','縣市界','鄉鎮界','城市','臺鐵車站','氣象站']
 const fields=['request','center','radius','bbox','area','interval','layers']
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}
 const norm=s=>s.normalize('NFKC').replaceAll('台','臺').trim()
 const split=s=>norm(s).split(/[,、與和及+]/).map(x=>x.trim())
 const decimal=s=>/^-?\d+(?:\.\d+)?$/.test(s)
 function request(raw){
  let s=norm(raw).replace(/\s/g,'').replace(/^(請)?(幫我)?(製作|畫出|繪製|畫)?(一張)?(以)?/,'').replace(/[。.]$/,'')
  // Parse unambiguous tens in distances; never rewrite a place name.
  s=s.replace(/([一二兩三四五六七八九]?十[一二三四五六七八九]?|[一二兩三四五六七八九])(?=公里|公尺)/g,t=>{
   const digit=c=>'〇一二三四五六七八九'.indexOf(c==='兩'?'二':c)
   if(!t.includes('十'))return digit(t)
   const [a,b]=t.split('十')
   return 10*digit(a||'一')+digit(b||'〇')
  })
  const p=new URLSearchParams()
  const ring=s.match(/^([^,]+?)(?:為中心,?|附近|周邊)?(?:半徑)?(\d+(?:\.\d+)?)公里(?:範圍)?(?:內)?(?:的)?(?:,)?/)
  if(ring){
   p.set('center',ring[1]);p.set('radius',ring[2]);s=s.slice(ring[0].length)
  }else{
   const area=s.match(/^([^,的]+)(?:的|,)/)
   check(area,'請補上地名、半徑與單位，或用「臺中市，鄉鎮界與河川」。')
   p.set('area',area[1]);s=s.slice(area[0].length)
  }
  const interval=s.match(/等高距(?:為)?(\d+)公尺/)
  if(interval){
   p.set('interval',interval[1])
   s=s.replace(interval[0],'')
  }
  s=s.replace(/等高線圖/g,'等高線').replace(/(?:並)?(?:加上|疊加|套疊|搭配|疊上)/g,',').replace(/[,、]+/g,',').replace(/^,|,$/g,'')
  const ls=s?split(s):[]
  if(interval&&!ls.includes('等高線'))ls.unshift('等高線')
  p.set('layers',ls.join(','))
  return p
 }
 function parse(args,cards,centers){
  const keys=[...args.keys()].filter(k=>fields.includes(k))
  check(new Set(keys).size===keys.length,'製圖參數重複。')
  check(!args.has('request')||keys.length===1,'請擇一使用中文需求或範圍參數。')
  const p=args.has('request')?request(args.get('request')):args
  const kinds=['center','area','bbox'].filter(k=>p.has(k))
  check(kinds.length===1,'請指定一種範圍，圓形、行政區或經緯度方框。')
  const kind=kinds[0],val=norm(p.get(kind)),q={}
  const params=new URLSearchParams()
  check(kind==='center'||!p.has('radius'),'半徑需要搭配中心點。')
  if(kind==='center'){
   const point=Object.hasOwn(centers,val)?centers[val]:null
   const xy=val.split(',').map(x=>x.trim())
   check(point||(xy.length===2&&xy.every(decimal)),'找不到這個中心點。請從清單選取，或改填經度,緯度。')
   q.center=val;q.xy=point?point.xy:xy.map(Number)
   if(point)q.center_source=point.source
   check(Math.abs(q.xy[0])<=180&&Math.abs(q.xy[1])<=85,'座標超出範圍，請依經度、緯度順序輸入。')
   q.radius=Number(p.get('radius'))
   check(decimal(p.get('radius'))&&q.radius>=1&&q.radius<=500,'請指定 1 至 500 公里的半徑。')
   q.name=val+' 周邊 '+q.radius+' 公里'
   params.set('center',val);params.set('radius',q.radius)
  }else if(kind==='area'){
   const matches=['全臺灣','全臺','臺灣','tw-county'].includes(val)?[cards['tw-county']]:Object.values(cards).filter(c=>['country','county','town'].includes(c.kind)&&(c.id===val||norm(c.title)===val))
   check(matches.length===1,'請用清單中的國家、縣市或完整鄉鎮市區名稱。')
   q.area=matches[0].id;q.name=q.area==='tw-county'?'臺灣（含離島）':matches[0].title;params.set('area',q.area)
  }else{
   const pts=val.split(',').map(v=>v.trim())
   check(pts.length===4&&pts.every(decimal),'請依西、南、東、北輸入四個度數，以逗號分隔。')
   q.bbox=pts.map(Number)
   const [w,s,e,n]=q.bbox
   check(-180<=w&&w<e&&e<=180&&e-w<=180&&-85<=s&&s<n&&n<=85,'請檢查西、南、東、北的順序。不可跨日界線。')
   q.name='自訂經緯度範圍';params.set('bbox',q.bbox.join(','))
  }
  q.layers=split(p.get('layers')||'').map(l=>({'河流':'河川','鄉鎮市區界':'鄉鎮界','測站':'氣象站'}[l]||l))
  check(q.layers.length&&q.layers.every(l=>layers.includes(l)),'圖層未指定或無法辨識。請確認選項，未支援的圖層不會自動替代。')
  check(new Set(q.layers).size===q.layers.length,'圖層重複，請只選一次。')
  params.set('layers',q.layers.join(','))
  if(q.center==='玉山'&&q.radius===10&&q.layers.length===1&&q.layers[0]==='等高線'&&
     args.has('request')&&(!p.has('interval')||p.get('interval')==='100'))return {stock:'yushan'}
  if(q.layers.includes('等高線')){
   q.interval=Number(p.get('interval'))
   check(/^\d+$/.test(p.get('interval'))&&q.interval>=10&&q.interval<=2000,'請指定等高距，限 10 至 2,000 公尺的整數。')
   params.set('interval',q.interval)
  }else check(!p.has('interval'),'指定等高距時請一併選擇等高線。')
  return {q,params}
 }
 function controls(cards){
  const el=k=>document.getElementById(k),form=el('composeForm')
  const kind=el('scopeKind'),value=el('scopeValue')
  const boxes=layers.map(k=>{
   const label=document.createElement('label'),b=document.createElement('input')
   b.type='checkbox';b.value=k;label.append(b,k);el('layerChecks').append(label)
   b.onchange=()=>{el('intervalBox').hidden=!boxes[0].checked}
   return b
  })
  let centers=null
  const load=async()=>{
   if(!centers)centers=await (await fetch('outlines/centers.json')).json()
   return centers
  }
  function adjust(){
   const k=kind.value
   el('radiusBox').hidden=k!=='center'
   el('valueHint').textContent={area:'完整地名，例如臺中市西屯區或日本',center:'選地名或輸入經度,緯度',bbox:'西、南、東、北（十進位度）'}[k]
   value.setAttribute('list',k==='bbox'?'':k+'List')
  }
  let loaded=false
  async function suggestions(){
   if(loaded)return
   const list=await load()
   for(const [id,items] of [['centerList',Object.keys(list)],['areaList',Object.values(cards).filter(c=>['country','county','town'].includes(c.kind)).map(c=>c.title)]]){
    el(id).replaceChildren(...items.map(k=>new Option(k,k)))
   }
   loaded=true
  }
  function fill(q){
   kind.value=q.center?'center':q.area?'area':'bbox'
   adjust()
   value.value=q.center||(q.area==='tw-county'?'臺灣':q.area==='TWN'?'TWN':cards[q.area]?.title)||q.bbox.join(',')
   el('scopeRadius').value=q.radius||5
   el('scopeInterval').value=q.interval||50
   boxes.forEach(b=>b.checked=q.layers.includes(b.value))
   boxes[0].onchange()
  }
  const defaults={center:{center:'玉山',radius:5,interval:50,layers:['等高線','氣象站']},
   area:{area:'county-66000',layers:['鄉鎮界','河川','臺鐵車站']},
   bbox:{bbox:[120.5,24,121,24.4],layers:['縣市界','河川','氣象站']}}
  fill(defaults.center)
  kind.onchange=()=>fill(defaults[kind.value])
  form.onsubmit=async ev=>{
   ev.preventDefault()
   const p=new URLSearchParams()
   p.set(kind.value,value.value)
   if(kind.value==='center')p.set('radius',el('scopeRadius').value)
   p.set('layers',boxes.filter(b=>b.checked).map(b=>b.value).join(','))
   if(boxes[0].checked)p.set('interval',el('scopeInterval').value)
   try{
    const {params}=parse(p,cards,await load())
    for(const [key,id] of [['title','aTitle'],['grid','aGrid'],['legend','aLegend'],['height','aHeight']])if(!el(id).checked)params.set(key,0)
    if(el('aColor').getAttribute('aria-pressed')==='true')params.set('style','color')
    location.assign('blank.html?'+params)
   }catch(e){el('formError').textContent=e.message}
  }
  return {fill,suggestions,parse:async args=>parse(args,cards,await load())}
 }
 function run(parsed,progress){
  const {q,params}=parsed
  return new Promise((resolve,reject)=>{
   const job=new Worker('workshop/compose-worker.js')
   const done=()=>{clearTimeout(kill);job.terminate()}
   const fail=m=>{done();reject(Error(m))}
   const kill=setTimeout(()=>fail('下載逾時，請稍後再試或選現成底圖。'),150000)
   job.onerror=()=>fail('無法啟動製圖，請重新整理。')
   job.onmessage=e=>{
    const result=JSON.parse(e.data)
    if(result.progress){progress(result.progress);return}
    if(result.error){fail(result.error);return}
    done()
    const {meta,geo,svg}=result
    const dem=meta.sources['等高線']
    const refs=[...Object.values(meta.sources),meta.boundary].filter(Boolean)
    const links=refs.map(o=>o.url||o.attribution)
    const credit=[...new Set(refs.map(o=>o.credit||'Mapzen Terrain Tiles'))].join(' · ')
    const missing=meta.empty.length?'範圍內查無可畫資料：'+meta.empty.join('、')+'。不可據此推論當地不存在。':''
    const notes=refs.map(o=>o.limit).filter(Boolean)
    const coverage=meta.local&&meta.bounds[1]<21?'含遠離島嶼，請用方框聚焦本島。':''
    const sample=q.layers.some(k=>['河川','城市'].includes(k))?'河川或城市僅選錄部分資料。':''
    const summary=(q.bbox?'西、南、東、北 '+q.bbox.join(', ')+' · ':'')+q.layers.join('、')+(dem?' · 等高距 '+q.interval+' 公尺':'')
    const method=[q.center?'中心 '+q.xy.join(', ')+'。WGS84 測地半徑。'+(q.center_source||'自訂座標。'):'',
     '圖面西、南、東、北 '+meta.bounds.map(n=>n.toFixed(5)).join(', ')+'。經度依中緯度縮放。',
     dem?'下載 '+dem.urls.length+' 幅高程分區，中心像素間距約 '+dem.center_pixel_m+' 公尺，僅繪正高程，不作導航。':'',...new Set(notes)].join(' ')
    resolve({id:'custom',kind:'custom',title:q.name,grid:true,params,raw:svg,geo,links,credit,method,note:summary+'。'+missing+coverage+sample})
   }
   job.postMessage(q)
  })
 }
 return {fields,parse,controls,run}
})()
if(typeof module!=='undefined')module.exports=MapComposer
