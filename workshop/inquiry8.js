'use strict'
const $=id=>document.getElementById(id)
const cards={tw:null,agriculture:'C75',industry:'C16',trade:'C72',transport:'C94',population:'C100'}
const labels={quiz:'學生卷',blank:'空白卷',key:'教師解答'}
const report=s=>$('status').textContent=s
const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
let py,previewUrl
function settings(search){
 const p=new URLSearchParams(search)
 for(const k of [...p.keys()]){
  if(/^utm_[a-z_]+$/.test(k)){p.delete(k);continue}
  if(!['topic','pair','style'].includes(k)||p.getAll(k).length!==1)throw Error('設定重複或不支援，請先檢查網址。')
 }
 const topic=p.size?p.get('topic'):'tw',pair=p.get('pair')??'1',style=p.get('style')??'bw'
 if(!Object.hasOwn(cards,topic)||!['1','0'].includes(pair)||!['bw','color'].includes(style)||location.hash)
  throw Error('請核對探究主題、卷別和列印設定。')
 return {topic,pair,style}
}
function share(){
 const p=new URLSearchParams({topic:$('topic').value,pair:$('pair').value,style:$('style').value})
 return location.origin+location.pathname+'?'+p
}
function lock(value){
 for(const el of document.querySelectorAll('button,select'))el.disabled=value
}
async function get(path){
 const r=await fetch(path+'?v=8',{cache:'no-cache'})
 if(!r.ok)throw Error('資料載入失敗，請重新整理。')
 return r.text()
}
function link(href,label){
 const a=document.createElement('a')
 a.href=href;a.textContent=label
 $('sources').append(a)
}
function sources(topic,fault){
 const card=cards[topic],box=$('sources')
 box.replaceChildren()
 if(!card){
  box.append('以 2024 年底鄉鎮市區戶籍人口合計除以土地面積合計，四捨五入至整數。對照本島 19 縣市簡化輪廓，密度包含全縣市。高程比較採縣內網格中心達 1,000 公尺以上的比例。甲乙卷共用同一筆地震紀錄。',document.createElement('br'))
  const urls=JSON.parse(py.runPython('json.dumps(taiwan["sources"])'))
  ;['內政部人口與面積','縣市界原始資料','水利署河川','NOAA 高程','USGS 地震'].forEach((name,i)=>link(urls[i],name))
  link('library/data/taiwan/TWPD2024.csv','下載鄉鎮統計')
  box.append(document.createElement('hr'))
  link(fault.url,fault.title)
  box.append(fault.note)
 }else{
  box.append('依國家代碼及指定年份讀取世界銀行統計，取至小數第二位。以 Natural Earth 城市位置搭配 NOAA 高程與河段作判讀。城市點位只供定位，國家統計不能推論個別城市。',document.createElement('br'))
  box.append(py.runPython('WDI[topic][2]+" 年。"+WDI[topic][3]'),document.createElement('br'))
  link('data/'+card+'.html','統計資料卡與授權')
  link('samples/'+card+'.csv','下載原表節錄')
  link('workshop/sources.txt','底圖與高程來源')
 }
}
function svg(form,mode){
 py.globals.set('args8',JSON.stringify([form,mode,$('style').value]))
 return py.runPython('exercise(*json.loads(args8))')
}
function imageUrl(form,mode){
 return URL.createObjectURL(new Blob([svg(form,mode)],{type:'image/svg+xml'}))
}
async function show(){
 lock(true);$('link').hidden=true
 $('form').hidden=$('pair').value==='0'
 if($('form').hidden)$('form').value='A'
 const mode=$('mode').value,form=$('form').value,preview=$('preview')
 try{
  if(previewUrl)URL.revokeObjectURL(previewUrl)
  preview.src=previewUrl=imageUrl(form,mode)
  await preview.decode()
  preview.alt=$('topic').selectedOptions[0].text+' · '+(form==='A'?'甲卷':'乙卷')+labels[mode]
  $('summary').textContent=$('form').hidden?'每份 PDF 含甲卷一頁。':'每份 PDF 含甲、乙卷各一頁。'
  history.replaceState(null,'',share())
  report('');lock(false)
 }catch{
  preview.removeAttribute('src');$('summary').textContent=''
  $('topic').disabled=false;report('無法確認資料或繪製地圖，已停止下載。請重新整理或改選主題。')
 }
}
async function download(mode){
 lock(true)
 try{
  py.runPython('batch=[]')
  for(const f of $('pair').value==='1'?['A','B']:['A']){
   report('正在製作'+(f==='A'?'甲卷':'乙卷')+'…')
   const image=new Image(),src=imageUrl(f,mode)
   try{image.src=src;await image.decode()}finally{URL.revokeObjectURL(src)}
   const c=document.createElement('canvas')
   c.width=image.naturalWidth*3;c.height=image.naturalHeight*3
   c.getContext('2d').drawImage(image,0,0,c.width,c.height)
   const jpg=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.96))
   py.globals.set('jpg',new Uint8Array(await jpg.arrayBuffer()))
   py.runPython('batch.append(('+c.width+','+c.height+',bytes(jpg)));del jpg')
   c.width=c.height=1
  }
  const data=py.runPython('document(batch,False)')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([data.toJs?data.toJs():data],{type:'application/pdf'}))
  a.download=$('topic').selectedOptions[0].text+'-'+labels[mode]+'-'+$('style').selectedOptions[0].text+'.pdf'
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);data.destroy?.();report('')
 }catch{report('無法匯出 PDF，請重新整理後再試。')}
 finally{py.runPython('batch=[]');lock(false)}
}
async function init(){
 const cfg=settings(location.search)
 for(const k in cfg)$(k).value=cfg[k]
 $('topic').onchange=()=>location.assign(share())
 for(const k of ['style','form','mode','pair'])$(k).onchange=show
 for(const [id,mode] of Object.entries({student:'quiz',empty:'blank',teacher:'key'}))$(id).onclick=()=>download(mode)
 $('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(share());report('已複製教師網址。')}
  catch{$('link').hidden=false;$('link').value=share();$('link').select();report('請手動複製教師網址。')}
 }
 report('正在載入瀏覽器 Python 與圖資…')
 const card=cards[cfg.topic]
 const engine=new Promise((ok,no)=>{
  const s=document.createElement('script')
  s.src=base+'pyodide.js'
  s.onload=()=>loadPyodide({indexURL:base}).then(ok,no)
  s.onerror=()=>no(Error('Python 載入失敗，請檢查網路。'))
  document.head.append(s)
 })
 const paths=card?['workshop/world8.py','workshop/world.json','workshop/landforms.json','samples/'+card+'.csv']:['workshop/tw8.py','workshop/tw8.json','workshop/fault8.json']
 const [engine8,sheet,code,main,extra,table]=await Promise.all([engine,get('workshop/sheet.py'),...paths.map(get)])
 py=engine8
 py.globals.set('main_json',main)
 py.runPython(sheet+'\n'+code)
 if(card){
  py.globals.set('topic',cfg.topic)
  py.globals.set('relief_json',extra)
  py.globals.set('table',table)
  py.runPython('world=json.loads(main_json);relief=json.loads(relief_json)\ndef exercise(*args):return draw_world(topic,world,relief,table,*args)')
 }else{
  py.runPython('taiwan=json.loads(main_json)\ndef exercise(*args):return draw_tw(taiwan,*args)')
 }
 sources(cfg.topic,card?null:JSON.parse(extra))
 await show()
}
init().catch(e=>report(e.message.length<90?e.message:'無法載入資料，請檢查網路後重新整理。'))
