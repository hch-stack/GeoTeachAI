'use strict'
const $=id=>document.getElementById(id)
const titles={island:'臺灣自然環境',terrain:'臺灣地形與海岸',taiwan:'臺灣地形與水系',local:'臺灣自然環境',world:'世界地形與水域',weather:'氣候與自然植被',ocean:'大氣環流與洋流',earth:'全球自然地理綜合',atlas:'世界區域地理延伸'}
const names={tw:'臺灣地形與水系',water:'世界水域',plates:'板塊',climate:'氣候與植被',wind:'風系',currents:'洋流',landforms:'地形區'}
const presets={island:'tw_ranges:1,plain:1,tw_rivers:1',terrain:'plain:1,basin:1,hill:1,shore:1',taiwan:'tw_ranges:2,tw_rivers:2,plain:2',local:'tw_ranges:2,tw_rivers:2,basin:2',world:'landforms:3,river:2,lake:2,strait:1,canal:1',weather:'climate:3',ocean:'wind:3,currents:4',earth:'landforms:3,river:2,lake:2,climate:3,wind:3,currents:4',atlas:'landforms:3,river:2,strait:2'}
let courses,banks,py,seed,cfg,pages,url,revision=0
function check(ok){if(!ok)throw Error('請核對年級、課綱主題、題數與網址參數。')}
async function get(file){
 const r=await fetch('workshop/'+file)
 if(!r.ok)throw Error('無法載入資料，請重新整理。')
 return r.text()
}
function report(msg){$('message').textContent=msg}
function fail(e){report(e.message.split('ValueError: ').pop().split('\n')[0]);$('preview').removeAttribute('src');lock(true)}
function lock(v){for(const id of ['page','student','teacher','empty','copy'])$(id).disabled=v}
function select(id,opts,value){
 const el=$(id)
 el.replaceChildren(...opts.map(([k,v])=>new Option(v,k)))
 el.value=value
 check(el.selectedIndex>=0)
}
function gradeChanged(course){
 const list=courses.filter(c=>c.grades.includes(+$('grade').value))
 select('course',list.map(c=>[c.id,titles[c.id]]),course??list[0].id)
}
function topics(spec){
 const course=courses.find(c=>c.id===$('course').value)
 $('refs').replaceChildren(...course.related.map(r=>{
  const p=document.createElement('p');p.textContent=r.code+'　'+r.content;return p
 }))
 const counts=new Map()
 for(const entry of (spec??presets[course.id]).split(',')){
  const [k,n,...rest]=entry.split(':')
  check(!rest.length&&course.topics.includes(k)&&!counts.has(k)&&/^[1-6]$/.test(n)&&+n<=Object.keys(banks[k].items).length)
  counts.set(k,+n)
 }
 $('options').replaceChildren(...course.topics.map(k=>{
  const l=document.createElement('label'),sel=document.createElement('select')
  sel.dataset.topic=k
  const total=Object.keys(banks[k].items).length
  for(let i=0;i<=Math.min(6,total);i++)sel.add(new Option(i?i+' 題':'不出題',i))
  sel.value=counts.get(k)||0
  l.append(banks[k].title+'（'+total+'）',sel)
  return l
 }))
}
function share(){
 const {counts,...opts}=cfg
 const params=new URLSearchParams({...opts,pair:cfg.pair?'1':'0',topics:Object.entries(counts).map(([k,n])=>k+':'+n).join(',')})
 return location.origin+location.pathname+'?'+params
}
function svg(i,form,mode){
 py.globals.set('page_args',JSON.stringify([i,form,mode]))
 return py.runPython('exam_page(cfg,banks,maps,*json.loads(page_args),pages)')
}
function preview(){
 const i=+$('page').value
 const content=svg(i,$('form').value,$('mode').value)
 if(url)URL.revokeObjectURL(url)
 url=URL.createObjectURL(new Blob([content],{type:'image/svg+xml'}))
 $('preview').src=url
}
const loaded=new Set()
async function update(){
 const token=++revision
 lock(true);$('link').hidden=true;$('preview').removeAttribute('src')
 try{
  const counts={}
  for(const s of document.querySelectorAll('[data-topic]'))if(+s.value)counts[s.dataset.topic]=+s.value
  cfg={grade:+$('grade').value,course:$('course').value,level:$('level').value,style:$('style').value,pair:$('pair').checked,seed,counts}
  $('levelNote').textContent={easy:'保留行政界與緯線，附題型提示。',normal:'保留參考緯線和基本題型提示。',hard:'移除參考緯線與分類提示，保留必要判讀資料。'}[cfg.level]
  $('form').hidden=!cfg.pair
  if(!cfg.pair)$('form').value='A'
  if(!Object.keys(counts).length)throw Error('請選擇至少一個主題的題數。')
  report('正在組卷…')
  py.globals.set('settings_json',JSON.stringify(cfg))
  pages=JSON.parse(py.runPython('cfg=json.loads(settings_json)\npages=plan(cfg,courses,banks)\njson.dumps(pages)'))
  const files=new Set()
  for(const [g] of pages){
   files.add(g==='tw'?'tw':'world')
   for(const f of ({tw:['tw_ranges','tw_rivers'],currents:['observations','drift'],landforms:['landforms'],plates:['plates'],water:['water']}[g]||[]))files.add(f)
  }
  await Promise.all([...files].filter(k=>!loaded.has(k)).map(async k=>{
   const data=await get(k+'.json')
   py.globals.set('raw_map',data);py.runPython("maps['"+k+"']=json.loads(raw_map)");loaded.add(k)
  }))
  if(token!==revision)return
  select('page',pages.map(([g],i)=>[i,(i+1)+' / '+pages.length+'　'+names[g]]),0)
  preview()
  const total=Object.values(counts).reduce((a,b)=>a+b,0)
  const shared=Object.entries(counts).reduce((a,[k,n])=>a+Math.max(0,2*n-Object.keys(banks[k].items).length),0)
  report('每卷 '+total+' 題，共 '+pages.length+' 頁'+(cfg.pair?'　甲乙卷共用 '+shared+' 個題點':''))
  history.replaceState(null,'',share());lock(false)
 }catch(e){if(token===revision)fail(e)}
}
async function download(mode){
 const controls=[...document.querySelectorAll('button,select')]
 const before=controls.map(e=>e.disabled)
 controls.forEach(e=>e.disabled=true)
 const summary=$('message').textContent
 try{
  py.runPython('batch=[]')
  for(const f of cfg.pair?['A','B']:['A'])for(let i=0;i<pages.length;i++){
   report('正在製作'+(f==='A'?'甲':'乙')+'卷　第 '+(i+1)+' 頁')
   const src=URL.createObjectURL(new Blob([svg(i,f,mode)],{type:'image/svg+xml'}))
   const img=new Image()
   try{img.src=src;await img.decode()}finally{URL.revokeObjectURL(src)}
   const c=document.createElement('canvas')
   c.width=img.naturalWidth*3;c.height=img.naturalHeight*3
   c.getContext('2d').drawImage(img,0,0,c.width,c.height)
   const blob=await new Promise(resolve=>c.toBlob(resolve,'image/jpeg',.95))
   py.globals.set('jpg',new Uint8Array(await blob.arrayBuffer()))
   py.runPython('batch.append(('+c.width+','+c.height+',bytes(jpg)))')
   c.width=c.height=1
  }
  const data=py.runPython('document(batch,False)')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([data.toJs?data.toJs():data],{type:'application/pdf'}))
  a.download=titles[cfg.course]+'-'+({quiz:'學生卷',blank:'空白卷',key:'教師解答'})[mode]+'-'+seed+'.pdf'
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);data.destroy?.();report(summary)
 }catch(e){report('匯出失敗，請減少頁數後再試。')}
 finally{py.runPython('batch=[]');controls.forEach((e,i)=>e.disabled=before[i])}
}
async function start(){
 lock(true)
 const args=new URLSearchParams(location.search)
 check([...args.keys()].every(k=>['grade','course','level','style','pair','seed','topics'].includes(k)&&args.getAll(k).length===1))
 const grade=args.get('grade')??'7'
 seed=args.get('seed')??'43'
 check(/^\d{1,10}$/.test(seed))
 const [cs,bs]=await Promise.all([get('courses.json'),get('banks.json')])
 courses=JSON.parse(cs);banks=JSON.parse(bs)
 select('grade',[5,6,7,8,9,10,11,12].map(n=>[n,n<7?'國小'+n+'年級':n<10?'國中'+n+'年級':'高中'+(n-9)+'年級']),grade)
 gradeChanged(args.get('course'));topics(args.get('topics'))
 $('level').value=args.get('level')??(+grade<7?'easy':+grade>=10?'hard':'normal')
 $('style').value=args.get('style')??'bw'
 check($('level').value&&$('style').value&&['0','1'].includes(args.get('pair')??'1'))
 $('pair').checked=args.get('pair')!=='0'
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 await new Promise((ok,no)=>{const s=document.createElement('script');s.src=base+'pyodide.js';s.onload=ok;s.onerror=()=>no(Error('Python 載入失敗，請檢查網路。'));document.head.append(s)})
 const [engine,sheet,exam]=await Promise.all([loadPyodide({indexURL:base}),get('sheet.py'),get('exam.py')])
 py=engine;py.globals.set('cs',cs);py.globals.set('bs',bs)
 py.runPython(sheet+'\n'+exam+'\ncourses=json.loads(cs);banks=json.loads(bs);maps={}')
 $('settings').disabled=false
 $('settings').onchange=e=>{
  if(e.target.id==='grade'){gradeChanged();$('level').value=+$('grade').value<7?'easy':+$('grade').value>=10?'hard':'normal'}
  if(['grade','course'].includes(e.target.id))topics()
  update()
 }
 $('style').onchange=update
 $('shuffle').onclick=()=>{seed=String(crypto.getRandomValues(new Uint32Array(1))[0]);update()}
 for(const id of ['form','page','mode'])$(id).onchange=()=>{if(!$('page').disabled)preview()}
 for(const [id,m] of Object.entries({student:'quiz',teacher:'key',empty:'blank'}))$(id).onclick=()=>download(m)
 $('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(share());$('copy').textContent='已複製';setTimeout(()=>$('copy').textContent='複製教師網址',1800)}
  catch{$('link').hidden=false;$('link').value=share();$('link').select()}
 }
 await update()
}
start().catch(fail)
