'use strict'
const $=id=>document.getElementById(id), $$=s=>[...document.querySelectorAll(s)]
const layers={relief:'高程分帶',plates:'板塊界線',flow:'平均流向',coast:'海岸線',borders:'國界',rivers:'主要河段',equator:'赤道',tropic:'北回歸線',grid:'經緯線 10°'}
const fixed={draw:['fixed','random'],mode:['blank','quiz','key'],style:['bw','color'],layout:['side','inline','map'],labels:['abc','han','num','circle','custom'],form:['A','B'],paper:['A4','A3']}
let regions,meta,q,py,pack,active,output,historyEdits=[],crop=false,editing=false,drag,oldURL
const say=s=>$('status').textContent=s
const blankEdits=()=>({A:{moves:{},notes:[]},B:{moves:{},notes:[]}})
const random=()=>String(crypto.getRandomValues(new Uint32Array(1))[0])
const inside=(box,p)=>p[1]>=box[0]&&p[1]<=box[2]&&p[2]>=box[1]&&p[2]<=box[3]
const valid=(ok,msg='網址設定不符合規則。請核對範圍、圖層或地點。')=>{if(!ok)throw Error(msg)}
const num=x=>Number(x.toFixed(2))
const offer=(list,v)=>list.some(x=>x===v)
function parse(search){
 const args=new URLSearchParams(search)
 for(const key of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term','fbclid','gclid'])args.delete(key)
 const plain=!['draw','places','pair','n','labels','custom','form','seed'].some(k=>args.has(k))&&(!args.has('mode')||args.get('mode')==='blank')
 const get=(name,d)=>args.get(name)??d
 const accepted=['v','region','layers','places','n','pair','seed','title','legend','custom','box','edits',...Object.keys(fixed)]
 for(const k of args.keys())valid(accepted.includes(k)&&args.getAll(k).length===1,'不支援或重複的參數：'+k)
 valid(get('v','1')==='1','這份設定的版本不相容。')
 const region=get('region','sea')
 valid(Object.hasOwn(regions,region),'目前沒有此地區，請改選已收錄的範圍。')
 const m=regions[region],s={region,plain,seed:get('seed','42'),custom:get('custom','')}
 valid(/^\d{1,10}$/.test(s.seed)&&s.custom.length<=99)
 for(const [k,opts] of Object.entries(fixed)){
   s[k]=get(k,k==='mode'?(plain?'blank':'quiz'):k==='layout'&&plain?'map':opts[0]);valid(opts.includes(s[k]))
 }
 for(const k of ['title','legend','pair']){
   const val=get(k,k==='pair'?'0':'1')
   valid(['0','1'].includes(val));s[k]=val==='1'
 }
 valid(s.pair||s.form==='A','乙卷需加上 pair=1。')
 s.box=args.has('box')?get('box').split(',').map(Number):[0,0,m.w,m.h]
 valid(s.box.length===4&&s.box.every(Number.isFinite))
 s.crop=s.box.join()!==[0,0,m.w,m.h].join()
 s.layers=get('layers',m.layers.filter(a=>!m.base?a!=='grid'&&!(region==='tw'&&a==='rivers'):a==='coast'||a===m.required).join(',')).split(',')
 valid(new Set(s.layers).size===s.layers.length&&s.layers.every(x=>m.layers.includes(x)),'此範圍沒有指定的圖層。')
 valid(!m.required||s.layers.includes(m.required),'請保留出題所需的主題圖層，或省略 layers。')
 const preferred=region==='tw'?['10002','10005','10008','10015','10013']:[]
 const available=[...new Set([...preferred,...Object.keys(m.points)])].filter(k=>inside(s.box,m.points[k]))
 const places=get('places',available.slice(0,s.draw==='fixed'?5:undefined).join(',')).split(',')
 s.pool=places.map(a=>available.find(k=>k===a||m.points[k][0]===a||
  (m.outline==='world'&&(a.toUpperCase()===k||a.replace('台','臺')===m.points[k][0]))||
  (m.outline==='town'&&m.title.slice(0,3)+m.points[k][0]===a.replace('台','臺'))))
 valid(s.pool.every(Boolean)&&new Set(s.pool).size===s.pool.length,'找不到指定地點、地點重複或地點不在範圍內。')
 s.n=Number(get('n',s.draw==='fixed'?s.pool.length:Math.min(5,s.pool.length)))
 valid(Number.isInteger(s.n)&&s.n>0&&s.n<=s.pool.length&&(s.draw==='random'||s.n===s.pool.length),'題數須在候選地點數量內，抽題請使用 draw=random。')
 if(m.outline)valid(s.n<=12,'輪廓圖每張最多 12 題。請減少題數或改用隨機抽題。')
 s.edits=args.has('edits')?JSON.parse(get('edits')):blankEdits()
 for(const f of ['A','B']){
   const e=s.edits[f]
   valid(e&&Array.isArray(e.notes)&&e.notes.length<=40&&Object.keys(e.moves).length<=20)
   for(const [k,pt] of Object.entries(e.moves))valid(/^\d+$/.test(k)&&Number(k)<s.n&&Array.isArray(pt)&&pt.length===2&&pt.every(Number.isFinite))
   for(const row of e.notes)valid(Array.isArray(row)&&row.length===6&&['text','mesh','arrow','box'].includes(row[0])&&row.slice(1,5).every(Number.isFinite)&&typeof row[5]==='string'&&row[5].length<=16)
 }
 return s
}
function share(){
 const params=new URLSearchParams({v:1,region:q.region,draw:q.draw,places:q.pool.join(','),layers:q.layers.join(','),mode:q.mode})
 if(q.plain)for(const k of ['draw','places'])params.delete(k)
 if(q.draw==='random'){params.set('n',q.n);params.set('seed',q.seed)}
 if(q.pair){params.set('pair','1');params.set('form',q.form)}
 if(q.labels==='custom')params.set('custom',q.custom)
 for(const k of ['style','labels','layout','paper'])if(q[k]!==fixed[k][0])params.set(k,q[k])
 for(const k of ['title','legend'])if(!q[k])params.set(k,'0')
 if(q.box.join()!==[0,0,meta.w,meta.h].join())params.set('box',q.box.join())
 if(JSON.stringify(q.edits)!==JSON.stringify(blankEdits()))params.set('edits',JSON.stringify(q.edits))
 return location.origin+location.pathname+'?'+params
}
function boxes(id,items,checked,onchange){
 const wrap=$(id);wrap.replaceChildren()
 for(const [k,val] of Object.entries(items)){
  const l=document.createElement('label'),b=document.createElement('input')
  b.type='checkbox';b.value=k;b.checked=checked.includes(k)
  b.disabled=id==='layers'&&k===meta.required
  if(id==='places'&&meta.outline&&q.draw==='fixed'&&q.pool.length>=12&&!b.checked)b.disabled=true
  b.onchange=()=>onchange(b.checked?[...checked,k]:checked.filter(x=>x!==k))
  l.append(b,val);wrap.append(l)
 }
}
function sync(){
 const rnd=q.draw==='random'
 $('region').value=q.region
 $('sheet').alt=meta.title+' · '+modes[q.mode]
 for(const k of ['pair','title','legend'])$(k).checked=q[k]
 for(const k of ['layout','style','labels','custom','paper'])$(k).value=q[k]
 $('custom').hidden=q.labels!=='custom'
 $('forms').hidden=!q.pair;$('random').hidden=!rnd
 $('n').replaceChildren(...q.pool.slice(0,meta.outline?12:20).map((_,i)=>new Option(i+1,i+1)));$('n').value=q.n
 for(const k of ['draw','form','mode'])for(const el of $$('[data-'+k+']'))el.setAttribute('aria-pressed',q[k]===el.dataset[k])
 $('selectTitle').textContent=(rnd?'候選地點':'增減練習地點')+'（'+q.pool.length+'）'
 boxes('layers',Object.fromEntries(meta.layers.map(k=>[k,meta.outline?(meta.outline==='world'?'國家與地區界線':'鄉鎮市區界線'):k==='borders'&&(meta.base||q.region)==='tw'?'縣市界':layers[k]])),q.layers,v=>{q.layers=v;update()})
 boxes('places',Object.fromEntries(Object.entries(meta.points).filter(([,p])=>inside(q.box,p)).map(([k,p])=>[k,p[0]])),q.pool,changePool)
 $('resetBox').hidden=!q.crop
 document.body.classList.toggle('portrait',(meta.base||q.region)==='tw')
}
function changePool(v){
 q.pool=v;q.n=q.draw==='fixed'?v.length:Math.min(v.length,q.n||5)
 resetEdits();update()
}
function resetEdits(){q.edits=blankEdits();historyEdits=[]}
function scene(form=q.form,mode=q.mode,style=q.style){
 const input=JSON.stringify({...q,...q.edits[form],form,mode,style})
 py.globals.set('request_json',input)
 try{return JSON.parse(py.runPython('render(request_json)'))}
 catch(e){throw Error(e.message.split('ValueError: ').pop().trim().split('\n')[0])}
 finally{py.globals.delete('request_json')}
}
function drawURL(svg){return URL.createObjectURL(new Blob([svg],{type:'image/svg+xml;charset=utf-8'}))}
function lock(disabled){
 for(const k of ['download','copy','single','zoom','edit','crop'])$(k).disabled=disabled
}
function update(){
 if(!meta)return
 q.crop=q.box.join()!==[0,0,meta.w,meta.h].join()
 sync();lock(true);output=null;$('summary').textContent=''
 if(!py||active!==q.region)return
 try{
  output=scene()
  if(q.pair)scene(q.form==='A'?'B':'A')
  if(oldURL)URL.revokeObjectURL(oldURL)
  $('sheet').src=oldURL=drawURL(output.svg)
  const msg=output.order.map(k=>meta.points[k][0]).join('、')
  $('summary').textContent=(q.pair?(q.form==='A'?'甲':'乙')+'卷 · 兩卷共用 '+output.overlap+' 題 ｜ ':'')+msg
  say(crop?'請在地圖上拖曳，框選要保留的範圍。':'')
  lock(false)
 }catch(e){output=null;$('sheet').removeAttribute('src');say(e.message)}
}
function popup(title,big=false){
 $('dialogTitle').textContent=title
 $('content').replaceChildren();$('modal').classList.toggle('big',big)
 if(!$('modal').open)$('modal').showModal()
 return $('content')
}
function button(root,txt,handler,cls=''){
 const b=document.createElement('button');b.textContent=txt;b.onclick=handler;b.className=cls;root.append(b)
}
function para(root,txt){const p=document.createElement('p');p.textContent=txt;root.append(p);return p}
function save(data,name,type){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a')
 a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),60000)
}
async function clipboard(value){
 try{await navigator.clipboard.writeText(value);say(q.plain?'已複製製圖網址。':'已複製。教師設定含答案，請勿當考卷發送。')}
 catch{const area=document.createElement('textarea');area.value=value;popup('請手動複製').append(area);area.select()}
}
function editor(show,select=false){
 editing=show;crop=select;drag=null;$('rubber').hidden=true
 $('editor').hidden=!show;$('edit').textContent=show?'完成編輯':'✎ 編輯標示'
 $('crop').textContent=select?'取消框選':'⛶　框選地圖範圍'
 $('canvas').parentNode.classList.toggle('active',show||select)
 $('note').hidden=$('tool').value!=='text'
 if(select||show)$('canvas').scrollIntoView({block:'center'})
}
function point(e){
 const r=$('canvas').getBoundingClientRect(),tw=(meta.base||q.region)==='tw'
 return [num((e.clientX-r.left)/r.width*(tw?792:1120)),num((e.clientY-r.top)/r.height*(tw?1120:792))]
}
function cropTo(box){
 const ids=Object.keys(meta.points).filter(k=>inside(box,meta.points[k]))
 if(!ids.length||box[2]-box[0]<meta.w*.1||box[3]-box[1]<meta.h*.1){say('請擴大框選範圍，至少包含一個參考點。');return}
 q.box=box;q.pair=q.pair&&ids.length>1
 if(!q.pair)q.form='A'
 q.labels='abc';editor(false);changePool(q.draw==='fixed'?ids.slice(0,5):ids)
}
function annotate(x,y,u,v){
 const e=q.edits[q.form],tool=$('tool').value
 const before=structuredClone(e)
 if(tool==='move'){
  const i=output.placed.findIndex(([a,b])=>Math.hypot(x-a,y-b)<23)
  if(i<0||q.mode==='blank'){say('請選擇填代號卷或教師解答卷，從代號中心拖曳。');return}
  e.moves[i]=[u,v]
 }else if(tool==='erase'){
  const i=e.notes.findLastIndex(([,a,b,c,d])=>x>=Math.min(a,c)-20&&x<=Math.max(a,c)+20&&y>=Math.min(b,d)-20&&y<=Math.max(b,d)+20)
  if(i<0){say('請點選自行加入的標示。');return}
  e.notes.splice(i,1)
 }else{
  if(e.notes.length>=40){say('每卷最多 40 個自訂標示。');return}
  e.notes.push([tool,x,y,tool==='text'?x:u,tool==='text'?y:v,tool==='text'?$('note').value.trim():''])
 }
 try{scene();historyEdits.push([q.form,before]);update()}
 catch(err){q.edits[q.form]=before;say(err.message)}
}
const cv=$('canvas')
cv.onpointerdown=e=>{
 if(!output||(!crop&&!editing))return
 e.preventDefault();cv.setPointerCapture(e.pointerId);drag=point(e)
}
cv.onpointermove=e=>{
 if(!drag)return
 const [u,v]=point(e),[x,y]=drag,r=$('rubber'),tw=(meta.base||q.region)==='tw'
 const sx=100/(tw?792:1120),sy=100/(tw?1120:792)
 r.hidden=false;Object.assign(r.style,{left:Math.min(x,u)*sx+'%',top:Math.min(y,v)*sy+'%',width:Math.abs(u-x)*sx+'%',height:Math.abs(v-y)*sy+'%'})
}
cv.onpointercancel=()=>{drag=null;$('rubber').hidden=true}
cv.onpointerup=e=>{
 if(!drag||!output)return
 const [x,y]=drag,[u,v]=point(e);cv.onpointercancel()
 if(!crop){annotate(x,y,u,v);return}
 const [dx,dy,k]=output.transform
 const [l,t,r,b]=q.box
 cropTo([num(Math.max(l,(Math.min(x,u)-dx)/k)),num(Math.max(t,(Math.min(y,v)-dy)/k)),num(Math.min(r,(Math.max(x,u)-dx)/k)),num(Math.min(b,(Math.max(y,v)-dy)/k))])
}
async function raster(svg,format){
 const img=new Image(),url=drawURL(svg)
 try{
  img.src=url;await img.decode()
  const canvas=document.createElement('canvas'),factor=q?.paper==='A3'?3.5:3
  canvas.width=img.naturalWidth*factor;canvas.height=img.naturalHeight*factor
  canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height)
  const blob=await new Promise(ok=>canvas.toBlob(ok,format,.97))
  valid(blob,'圖片太大，請改用 SVG。')
  const data=new Uint8Array(await blob.arrayBuffer())
  const result=[canvas.width,canvas.height,data];canvas.width=canvas.height=1
  return result
 }finally{URL.revokeObjectURL(url)}
}
const modes={blank:'空白卷',quiz:'填代號卷',key:'教師解答卷'}
async function download(kind,format='pdf'){
 if(!output)return
 const current=kind==='one'
 const forms=current||!q.pair?[q.form]:['A','B']
 const pages=current?[q.mode]:kind==='teacher'?['key']:kind==='students'?['blank','quiz']:Object.keys(modes)
 const dest=popup('準備下載')
 const msg=para(dest,'正在產生檔案…')
 $('modal').querySelector('button').disabled=true;$('modal').oncancel=e=>e.preventDefault()
 try{
  py.runPython('batch=[]')
  let i=0
  for(const f of forms)for(const mode of pages){
   msg.textContent='正在製作 '+(++i)+' / '+forms.length*pages.length
   const svg=scene(f,mode).svg
   const fn=(q.pair?(f==='A'?'甲卷-':'乙卷-'):'')+modes[mode]+'-'+(q.style==='bw'?'黑白':'彩色')
   if(format==='svg'){save(svg,fn+'.svg','image/svg+xml');return}
   if(format==='zip'){
    py.globals.set('svg_file',svg);py.globals.set('filename',fn+'.svg')
    py.runPython('batch.append((filename,svg_file))')
   }else{
    const [w,h,bytes]=await raster(svg,format==='png'?'image/png':'image/jpeg')
    if(format==='png'){save(bytes,fn+'.png','image/png');return}
    py.globals.set('jpg',bytes)
    py.runPython('batch.append(('+w+','+h+',bytes(jpg)))')
   }
  }
  const data=py.runPython(format==='zip'?'archive(batch)':q.paper==='A3'?'document(batch,True)':'document(batch,False)')
  const file=current?((q.pair?(q.form==='A'?'甲卷-':'乙卷-'):'')+modes[q.mode]):({teacher:'教師解答',students:'學生專用',all:'三卷合訂-含解答'})[kind]
  save(data.toJs?data.toJs():data,file+'-'+(q.style==='bw'?'黑白':'彩色')+'.'+format,format==='zip'?'application/zip':'application/pdf')
  data.destroy?.()
 }catch(e){say('下載失敗，請改用單張 SVG。'+e.message)}
 finally{py.runPython('batch=[]');for(const k of ["jpg","svg_file"])if(py.globals.has(k))py.globals.delete(k)
 $('modal').querySelector('button').disabled=false;$('modal').oncancel=null;$('modal').close()}
}
function files(){
 const box=popup('下載與列印')
 if(q.plain){
  para(box,q.paper+' · '+$('style').selectedOptions[0].text)
  for(const f of ['pdf','png','svg'])button(box,f.toUpperCase(),()=>download('one',f))
  return
 }
 para(box,q.paper+' · '+$('style').selectedOptions[0].text+' · '+(q.pair?'甲、乙兩卷':'單一題組')+'。可在預覽下方切換彩色或黑白。')
 para(box,'發給學生 · 只有空白卷和填代號卷，請檢查自訂文字與代號。')
 button(box,'學生專用 PDF',()=>download('students'),'green')
 button(box,'學生圖檔 ZIP',()=>download('students','zip'))
 para(box,'教師留存 · 以下含答案或完整出題設定。')
 button(box,'教師解答 PDF',()=>download('teacher'))
 button(box,'三卷合訂 PDF',()=>download('all'))
 button(box,'三卷向量圖 ZIP',()=>download('all','zip'))
 para(box,'只下載目前預覽的'+modes[q.mode])
 for(const f of ['pdf','png','svg'])button(box,f.toUpperCase(),()=>download('one',f))
 para(box,'保存設定，下次可再修改。')
 button(box,'儲存教師設定',()=>save(JSON.stringify({version:1,query:new URL(share()).search}),'教師設定.json','application/json'))
 button(box,'讀取教師設定',()=>{
  const file=document.createElement('input');file.type='file';file.accept='.json'
  file.onchange=async()=>{try{
   valid(file.files[0].size<60000)
   const config=JSON.parse(await file.files[0].text())
   valid(config.version===1&&typeof config.query==='string'&&config.query.startsWith('?'))
   parse(config.query);location.search=config.query
  }catch{para(box,'無法辨識此設定檔。')}}
  file.click()
 })
}
function actions(){
 $('download').onclick=files;$('single').onclick=()=>download('one')
 $('copy').onclick=()=>clipboard(share())
 $('recommend').onclick=()=>{
  const area=document.createElement('textarea')
  area.value='站內不足或讀取受阻，主動搜尋政府、國際組織或研究機構原表。分列站內外來源與網址，核對年份、範圍、定義及單位，查證後先討論再製圖。替代須說明差異並經同意。無法查證明說，不猜數字。外部資料只供查證或討論，不可自行加入本站題庫或製圖參數。\n請依照 GeoTeachAI 空白地圖工坊 https://hch-stack.github.io/GeoTeachAI/workshop/guide.txt 的規則，為'+meta.title+'（region='+q.region+'）推薦 '+q.n+' 個適合練習的地點，說明教學理由，提供可開啟的教師製圖網址。只從以下項目選取：'+Object.keys(meta.points).filter(k=>inside(q.box,meta.points[k])).map(k=>k+'='+meta.points[k][0]).join('、')+'。'+(q.pair?'請產生甲乙卷。':'')+'\n我的教學目標：'
  const box=popup('交給我的 AI');para(box,'補上教學目標，複製給你使用的 AI。開啟回傳的教師網址後，核對地點再下載。')
  box.append(area);button(box,'複製給我的 AI',()=>{const v=area.value;$('modal').close();clipboard(v)},'green')
 }
 $('zoom').onclick=()=>{const img=new Image();img.src=oldURL;popup('放大預覽 · 可左右捲動',true).append(img)}
 $('region').onchange=()=>location.search='?region='+$('region').value
 $('shuffle').onclick=()=>{q.seed=random();resetEdits();update()}
 $('all').onclick=()=>{
  const ids=Object.keys(meta.points).filter(k=>inside(q.box,meta.points[k]))
  if(meta.outline&&ids.length>12&&q.draw==='fixed')return say('輪廓圖每張最多 12 題。請切換至隨機抽題再全選。')
  changePool(ids)
 }
 $('none').onclick=()=>changePool([])
 for(const k of ['pair','title','legend'])$(k).onchange=()=>{q[k]=$(k).checked;if(!q.pair)q.form='A';update()}
 for(const k of ['n','layout','style','labels','custom','paper'])$(k).onchange=()=>{
  q[k]=k==='n'?Number($(k).value):$(k).value.replaceAll('，',',')
  if(['n','layout'].includes(k))resetEdits()
  if(k==='labels'&&q.labels==='custom'&&!q.custom)q.custom=Array.from({length:q.n},(_,i)=>String(i+1)).join(',')
  update()
 }
 for(const k of ['draw','form','mode'])for(const b of $$('[data-'+k+']'))b.onclick=()=>{
  if(q[k]===b.dataset[k])return
  q[k]=b.dataset[k]
  if(k==='draw'){
   resetEdits()
   if(q.draw==='random'){q.seed=random();q.n=q.n||5;$('all').click();return}
   q.pool=output?.order||q.pool.slice(0,q.n);q.form='A';q.n=q.pool.length
  }
  update()
 }
 $('edit').onclick=()=>{editor(!editing);update()}
 $('tool').onchange=()=>editor(true)
 $('undo').onclick=()=>{const prev=historyEdits.pop();if(prev){q.form=q.pair?prev[0]:'A';q.edits[prev[0]]=prev[1];update()}}
 $('clear').onclick=()=>{historyEdits.push([q.form,q.edits[q.form]]);q.edits[q.form]=blankEdits()[q.form];update()}
 $('crop').onclick=()=>{editor(false,!crop);update()}
 $('resetBox').onclick=()=>cropTo([0,0,meta.w,meta.h])
}
async function get(file){
 const r=await fetch('workshop/'+file+'?v=9',{cache:'no-cache'})
 if(!r.ok)throw Error('資料讀取失敗，請重新整理。')
 return r.text()
}
async function python(){
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 await new Promise((ok,no)=>{const script=document.createElement('script');script.src=base+'pyodide.js';script.onload=ok;script.onerror=()=>no(Error('Python 載入失敗，請確認網路。'));document.head.append(script)})
 return loadPyodide({indexURL:base})
}
async function start(){
 lock(true)
 const [legacy,nature,outlines]=await Promise.all([get('regions.json'),get('nature.json').catch(()=>'{}'),get('extra7.json').catch(()=>'{}')])
 regions={}
 $('region').replaceChildren()
 for(const [title,json] of [['地名定位',legacy],['自然地理',nature],['國家與鄉鎮輪廓',outlines]]){
  const group=document.createElement('optgroup');group.label=title
  const items=JSON.parse(json)
  Object.assign(regions,items)
  for(const [k,d] of Object.entries(items))group.append(new Option(d.title,k))
  $('region').append(group)
 }
 $('region').onchange=()=>location.search='?region='+$('region').value
 q=parse(location.search);meta=regions[q.region]
 window.showLessons?.('blank',[q.region])
 $('source').innerHTML=(meta.base||q.region)==='tw'?'本島 19 縣市，未含離島。代號為境內代表點。<a href="https://data.gov.tw/dataset/130549">內政部地政司</a> 2025-10-31 村里界合併簡化，政府資料開放授權條款第 1 版。北回歸線以 23.5°N 近似。<a href="https://data.gov.tw/dataset/25780">水利署</a>選錄 11 條河川同名河段，非完整河網。':'<a href="https://www.naturalearthdata.com/">Natural Earth</a> v5.1.2 公眾領域，1:50m，等距圓柱投影。僅含選定城市與主要河段，國界依資料集表達，僅供教學。'
 if(meta.outline){
  $('topicNote').textContent=meta.task+'。'+meta.hint+' 每張最多 12 題，密集區建議框選放大。'
  $('source').textContent=meta.credit+' '+meta.hint
  const a=document.createElement('a')
  a.href=meta.outline==='town'?'https://data.gov.tw/dataset/130549':'https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/'
  a.textContent=' 原始資料來源'
  $('source').append(a)
 }
 if(meta.base){
  $('topicNote').textContent=meta.task+'。'+meta.hint
  $('source').textContent=meta.credit+'。'+meta.hint+(meta.base==='tw'?' 臺灣本島，內政部地政司村里界合併簡化。':' Natural Earth 世界底圖，等距圓柱投影。')
  $('source').insertAdjacentHTML('beforeend',' <a href="workshop/sources.txt">查核題點與資料來源</a>')
 }
 document.body.classList.toggle('archive',!q.plain)
 if(q.plain){
  modes.blank='空白底圖'
  $('tool').value='arrow'
  $('topicNote').textContent=meta.hint||'勾選想保留的圖層。圖名和圖例可在更多設定關閉。'
 }
 actions();update();say('首次載入瀏覽器 Python，請稍候。')
 const extra=meta.required==='flow'?'observations':q.region
 const [engine,program,raw,addon]=await Promise.all([python(),get('sheet.py'),get((meta.base||q.region)+'.json'),meta.base?get(extra+'.json'):null])
 let data=raw
 if(meta.base){
  const base=JSON.parse(raw),layer=JSON.parse(addon)
  if(meta.required==='flow')base.flow=layer
  else Object.assign(base.paths,layer)
  data=JSON.stringify({...base,...meta})
 }
 const frame=regions[meta.base||q.region].bounds
 if(frame)data=JSON.stringify({...JSON.parse(data),bounds:frame})
 py=engine;py.globals.set('pack_json',data)
 py.runPython(program+'\nregion_data=json.loads(pack_json)')
 active=q.region;update()
}
if(!document.documentElement.classList.contains('atlas-view'))start().catch(e=>{say(e.message+' ');const a=document.createElement('a');a.href='blank.html';a.textContent='回到預設地圖';$('status').append(a)})
import('../map-navigation.js')
