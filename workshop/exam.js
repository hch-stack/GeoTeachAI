'use strict'
const $=id=>document.getElementById(id)
const titles={readmap:'地形剖面與地圖判讀',chart:'氣候圖與全球分布',junior:'自然地理讀圖練習',island:'臺灣自然環境',terrain:'臺灣地形與海岸',taiwan:'臺灣地形與水系',local:'臺灣自然環境',world:'世界地形與水域',weather:'氣候與自然植被',ocean:'大氣環流與洋流',earth:'全球自然地理綜合',atlas:'世界區域地理延伸'}
const names={profile:'等高線與剖面',monthly:'氣候圖',zones:'氣候帶',potential:'典型植被',tw:'臺灣地形與水系',water:'世界水域',plates:'板塊',climate:'氣候與植被',wind:'風系',currents:'洋流',landforms:'地形區'}
const presets={readmap:'profile:1,landforms:2',chart:'monthly:1,zones:1,potential:1',junior:'profile:1,monthly:1',island:'tw_ranges:1,plain:1,tw_rivers:1',terrain:'plain:1,basin:1,hill:1,shore:1',taiwan:'tw_ranges:2,tw_rivers:2,plain:2',local:'tw_ranges:2,tw_rivers:2,basin:2',world:'landforms:3,river:2,lake:2,strait:1,canal:1',weather:'climate:3',ocean:'wind:3,currents:4',earth:'landforms:3,river:2,lake:2,climate:3,wind:3,currents:4',atlas:'landforms:3,river:2,strait:2'}
let courses,banks,py,seed,cfg,pages,url,revision=0
function check(ok){if(!ok)throw Error('請核對年級、課綱主題、題數與網址參數。')}
async function get(file){
 const r=await fetch('workshop/'+file+'?v=7',{cache:'no-cache'})
 if(!r.ok)throw Error('無法載入資料，請重新整理。')
 return r.text()
}
function report(msg){$('message').textContent=msg}
function fail(e){report(e.message.split('ValueError: ').pop().split('\n')[0]);$('preview').removeAttribute('src');lock(true)}
function lock(v){for(const id of ['page','student','teacher','empty','copy','shareBank','prompt','store'])$(id).disabled=v}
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
let pools={},recommendations
const storeKey='geoteachai.exam.v1'
function poolSpec(){
 return Object.entries(pools).map(([k,ids])=>k+':'+ids.join('.')).join(',')
}
function preparePools(spec){
 pools={}
 const course=courses.find(c=>c.id===$('course').value)
 if(spec!==null){
  for(const entry of spec.split(',')){
   const [k,list,...rest]=entry.split(':')
   check(!rest.length&&course.topics.includes(k)&&!Object.hasOwn(pools,k)&&list!==undefined)
   const ids=list?list.split('.'):[]
   check(ids.every(id=>Object.hasOwn(banks[k].items,id))&&new Set(ids).size===ids.length)
   pools[k]=ids
  }
 }
 $('pool').replaceChildren(...course.topics.map(k=>{
  const box=document.createElement('details'),head=document.createElement('summary')
  const sel=document.querySelector('[data-topic="'+k+'"]')
  const items=banks[k].items,all=Object.keys(items),selected=pools[k]??all
  check(+sel.value<=selected.length)
  const tick=all.map(id=>{
   const l=document.createElement('label'),input=document.createElement('input')
   input.type='checkbox';input.value=id;input.checked=selected.includes(id)
   const d=items[id]
   const hint=d.cue?d.source:['wind','zones','potential'].includes(k)?d.ll.join('°, ')+'°':''
   l.append(input,d.name+(hint?' · '+hint:''))
   return l
  })
  function refresh(initial=false){
   const ids=tick.filter(l=>l.firstChild.checked).map(l=>l.firstChild.value)
   // Preserve explicit all-item lists on load. A later bank expansion must not broaden them.
   if(ids.length===all.length&&(!initial||!Object.hasOwn(pools,k)))delete pools[k]
   else pools[k]=ids
   head.textContent=banks[k].title+'　'+ids.length+' / '+all.length
   for(const o of sel.options)o.disabled=+o.value>ids.length
   if(ids.length===0)sel.value=0
   if(!initial&&ids.length<+sel.value)$('feedback').textContent=banks[k].title+'候選不足，請調低題數或增加勾選。'
   if(!initial)update()
  }
  box.append(head)
  for(const flag of [true,false]){
   const b=document.createElement('button')
   b.textContent=flag?'全選':'清空'
   b.onclick=()=>{for(const l of tick)l.firstChild.checked=flag;refresh()}
   box.append(b)
  }
  box.append(...tick)
  box.onchange=e=>{e.stopPropagation();refresh()}
  refresh(true)
  return box
 }))
 $('feedback').textContent='勾選範圍後，請在下方確認各主題題數。'
}
function library(){
 const feedback=t=>$('feedback').textContent=t
 function read(){
  const records=JSON.parse(localStorage.getItem(storeKey)||'[]')
  check(Array.isArray(records));return records
 }
 function list(rows){
  const sel=$('saved')
  sel.replaceChildren(...rows.map(([name],i)=>new Option(name,i)))
  sel.disabled=$('restore').disabled=$('remove').disabled=!rows.length
 }
 try{list(read())}catch{feedback('瀏覽器無法儲存，仍可複製教師網址。')}
 $('store').onclick=()=>{
  if($('student').disabled)return feedback('請先完成有效的題目設定。')
  const name=$('bankName').value.trim()
  if(!name)return feedback('請先填入題庫名稱。')
  try{
   const rows=read()
   if(rows.some(r=>r[0]===name)&&!confirm('覆寫同名題庫？'))return
   const next=[[name,new URL(share()).search],...rows.filter(r=>r[0]!==name)]
   localStorage.setItem(storeKey,JSON.stringify(next));list(next);feedback('已儲存，可從清單套用。')
  }catch{feedback('儲存失敗，請複製教師網址備份。')}
 }
 $('restore').onclick=()=>{
  const row=read()[+$('saved').value]
  if(row&&row[1].startsWith('?'))location.search=row[1]
 }
 $('remove').onclick=()=>{
  const rows=read(),i=+$('saved').value
  if(rows[i]&&confirm('刪除「'+rows[i][0]+'」？')){
   rows.splice(i,1);localStorage.setItem(storeKey,JSON.stringify(rows));list(rows);feedback('已刪除。')
  }
 }
 $('shareBank').onclick=async()=>{
  $('hand').value=share();$('hand').hidden=false
  try{await navigator.clipboard.writeText($('hand').value);feedback('已複製題庫網址。其他教師開啟後可另存自己的版本。')}
  catch{$('hand').select();feedback('請手動複製網址。')}
 }
 $('prompt').onclick=async()=>{
  if($('student').disabled)return feedback('請先完成有效的題目設定。')
  const form=cfg.pair?'甲乙卷'+(cfg.disjoint==='1'?'，兩卷各主題題點完全不重複':''):'單卷'
  const text='站內不足或讀取受阻，主動搜尋政府、國際組織或研究機構原表。分列站內外來源與網址，核對年份、範圍、定義及單位，查證後先討論再製圖。替代須說明差異並經同意。無法查證明說，不猜數字。外部資料只供查證或討論，不可自行加入本站題庫或製圖參數。\n請使用 GeoTeachAI https://hch-stack.github.io/GeoTeachAI/ 為 '+cfg.grade+' 年級製作'+form+'，每卷 '+Object.values(cfg.counts).reduce((sum,n)=>sum+n,0)+' 題。保留網址中的年級、難度、色彩、題數、卷別及限定範圍。若不符合請說明，勿自行更換條件。請回覆一個可點擊的教師組卷網址。\n'+share()+'\n'+Object.entries(cfg.counts).map(([k,n])=>banks[k].title+' '+n+' 題，'+(pools[k]?.map(id=>banks[k].items[id].name+'（'+id+'）').join('、')||'全選')).join('\n')
  $('hand').value=text;$('hand').hidden=false
  try{await navigator.clipboard.writeText(text);feedback('已複製，請貼給自己的 AI。')}catch{$('hand').select();feedback('請手動複製文字。')}
 }
}

function topics(spec,allowed=null){
 const course=courses.find(c=>c.id===$('course').value)
 $('refs').replaceChildren(...course.related.map(r=>{
  const p=document.createElement('p');p.textContent=r.code+'　'+r.content
  const hit=recommendations[r.code]
  if(r.code!=='地Aa-Ⅳ-1'&&hit&&courses.find(c=>c.id===hit.course).grades.includes(+$('grade').value)){
   const btn=document.createElement('button');btn.textContent='套用建議配題'
   btn.onclick=()=>{if(!Object.keys(pools).length||confirm('改用建議配題並重設已教範圍？')){gradeChanged(hit.course);topics(hit.topics);update()}}
   p.append(document.createElement('br'),btn)
  }
  return p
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
 preparePools(allowed)
}
function share(){
 const {counts,pools:choices,...opts}=cfg
 const params=new URLSearchParams({...opts,total:Object.values(counts).reduce((sum,n)=>sum+n,0),pair:cfg.pair?'1':'0',topics:Object.entries(counts).map(([k,n])=>k+':'+n).join(',')})
 if(Object.keys(choices).length)params.set('pool',poolSpec())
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
 lock(true);$('link').hidden=true;$('hand').hidden=true;$('preview').removeAttribute('src')
 try{
  const counts={}
  for(const s of document.querySelectorAll('[data-topic]'))if(+s.value)counts[s.dataset.topic]=+s.value
  $('balance').disabled=$('disjoint').disabled=!$('pair').checked
  $('pairNote').hidden=!$('pair').checked
  window.showLessons?.("exam",Object.keys(counts),+$("grade").value,pools)
  cfg={disjoint:$('pair').checked&&$('disjoint').checked?'1':'0',balance:$('balance').checked?'1':'0',grade:+$('grade').value,course:$('course').value,level:$('level').value,style:$('style').value,pair:$('pair').checked,seed,counts,pools}
  $('levelNote').textContent={easy:'保留行政界與緯線，附題型提示。',normal:'保留參考緯線和基本題型提示。',hard:'移除參考緯線與分類提示，保留必要判讀資料。'}[cfg.level]
  $('form').hidden=!cfg.pair
  if(!cfg.pair)$('form').value='A'
  if(!Object.keys(counts).length)throw Error('請選擇至少一個主題的題數。')
  for(const [k,n] of Object.entries(counts)){
   const available=(pools[k]??Object.keys(banks[k].items)).length
   const needed=cfg.disjoint==='1'?2*n:n
   if(needed>available)throw Error(banks[k].title+'每卷 '+n+' 題，'+(cfg.disjoint==='1'?'兩卷不重複':'')+'需至少 '+needed+' 個題點，目前只有 '+available+' 個。請增加勾選或減少題數。')
  }
  report('正在組卷…')
  const files=new Set()
  for(const g of Object.keys(counts).map(k=>banks[k].group)){
   if(['profile','monthly','zones','potential'].includes(g)){files.add(g==='profile'?'sections':g);continue}
   files.add(g==='tw'?'tw':'world')
   for(const f of ({tw:['tw_ranges','tw_rivers'],currents:['observations','drift'],landforms:['landforms'],plates:['plates'],water:['water']}[g]||[]))files.add(f)
  }
  await Promise.all([...files].filter(k=>!loaded.has(k)).map(async k=>{
   const data=await get(k+'.json')
   py.globals.set('raw_map',data);py.runPython("maps['"+k+"']=json.loads(raw_map)");loaded.add(k)
  }))
  if(token!==revision)return
  py.globals.set('settings_json',JSON.stringify(cfg))
  pages=JSON.parse(py.runPython('cfg=json.loads(settings_json)\npages=plan(cfg,courses,banks,maps)\njson.dumps(pages)'))
  // Verify the actual planned rows before enabling download or sharing.
  const rows=pages.flatMap(([g,items])=>items)
  check(rows.every(([k])=>Object.hasOwn(counts,k)))
  let shared=0
  for(const [k,n] of Object.entries(counts)){
   const selected=rows.filter(([topic])=>topic===k)
   check(selected.length===n)
   const [a,b]=[1,2].map(i=>new Set(selected.map(r=>r[i])))
   const allowed=pools[k]??Object.keys(banks[k].items)
   check(a.size===n&&b.size===n&&[...a,...b].every(id=>allowed.includes(id)))
   shared+=[...a].filter(id=>b.has(id)).length
  }
  if(cfg.disjoint==='1'&&shared)throw Error('兩卷有重複題點，已停止製卷。')
  select('page',pages.map(([g],i)=>[i,(i+1)+' / '+pages.length+'　'+names[g]]),0)
  preview()
  const total=Object.values(counts).reduce((a,b)=>a+b,0)
  const label=$('grade').selectedOptions[0].text
  report(label+' · '+(cfg.pair?'甲乙卷':'單卷')+' · 每卷 '+total+' 題，共 '+pages.length+' 頁'+(cfg.pair?'　甲乙卷共用 '+shared+' 個題點'+(shared?'，若要完全不同，請將各主題候選數增至題數的兩倍。':''):''))
  const restrictions=Object.keys(counts).filter(k=>pools[k]).map(k=>{
   const ids=pools[k]
   if(ids.length>5)return banks[k].title+' '+ids.length+' 個（詳見我的題庫）'
   return ids.map(id=>{
    const item=banks[k].items[id]
    return k==='climate'?item.source:['wind','zones','potential'].includes(k)?item.name+'（'+id+'）':item.name
   }).join('、')
  })
  if(restrictions.length)$('message').append('　限定題點：'+restrictions.join('、'))
  history.replaceState(null,'',share());lock(false)
 }catch(e){if(token===revision)fail(e)}
}
async function download(mode){
 const controls=[...document.querySelectorAll('button,select,input')]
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
 const [cs,baseBanks,extra,rec]=await Promise.all(['courses','banks','practice','recommendations'].map(k=>get(k+'.json')))
 recommendations=JSON.parse(rec);const bs=JSON.stringify({...JSON.parse(baseBanks),...JSON.parse(extra)})
 courses=JSON.parse(cs);banks=JSON.parse(bs)
 const args=examArgs(location.search,courses,banks)
 const grade=args.get('grade')??'7'
 seed=args.get('seed')??'43'
 check(/^\d{1,10}$/.test(seed))
 $('disjoint').checked=args.get('disjoint')==='1'
 $('balance').checked=args.get('balance')==='1'
 select('grade',[5,6,7,8,9,10,11,12].map(n=>[n,n<7?'國小'+n+'年級':n<10?'國中'+n+'年級':'高中'+(n-9)+'年級']),grade)
 gradeChanged(args.get('course'));topics(args.get('topics'),args.get('pool'));library()
 $('level').value=args.get('level')??(+grade<7?'easy':+grade>=10?'hard':'normal')
 $('style').value=args.get('style')??'bw'
 check($('level').value&&$('style').value&&['0','1'].includes(args.get('pair')??'1'))
 $('pair').checked=args.get('pair')!=='0'
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 await new Promise((ok,no)=>{const s=document.createElement('script');s.src=base+'pyodide.js';s.onload=ok;s.onerror=()=>no(Error('Python 載入失敗，請檢查網路。'));document.head.append(s)})
 const [engine,sheet,exam,practice]=await Promise.all([loadPyodide({indexURL:base}),get('sheet.py'),get('exam.py'),get('practice.py')])
 py=engine;py.globals.set('cs',cs);py.globals.set('bs',bs)
 py.runPython(sheet+'\n'+practice+'\n'+exam+'\ncourses=json.loads(cs);banks=json.loads(bs);maps={}')
 $('settings').disabled=false
 $('settings').onchange=e=>{
  if(e.target.closest('#mine'))return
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
