const get=id=>document.getElementById(id)
document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{
 const target=get(button.dataset.copy)
 try{await navigator.clipboard.writeText(target.textContent);button.textContent=button.id==='copyDraft'?'已複製，請貼到 Google 表單':'已複製，請貼到 AI 對話'}
 catch{const d=target.closest('details');if(d)d.open=true;target.hidden=false;window.getSelection().selectAllChildren(target);button.textContent='請手動複製反白內容'}
})
if(get('search')){
 const q=get('search'),topic=get('topic'),kind=get('kind')
 q.value=new URLSearchParams(location.search).get('q')||''
 const norm=x=>x.normalize('NFKC').toLowerCase().replaceAll('台','臺')
 const items=[...document.querySelectorAll('[data-topic]')].map(el=>[el,norm(el.textContent+" "+el.dataset.keywords)])
 if(location.pathname.endsWith('/directory.html')){
   searchDirectory(q,topic,kind,items,norm)
 }else searchCharts(q,topic,kind,items,norm)
}

function searchCharts(q,topic,kind,items,norm){
 const coreLink=document.createElement('a')
 coreLink.textContent='在核心資料庫查詢同一主題 →'
 get('count').after(coreLink)
 // Keep literal matches. Also accept adjacent place, topic and metric words
 // in any order, requiring every term, including dates and geographic scope.
 let maps
 function filter(){
   const phrase=norm(q.value.trim())
   const exact=phrase.split(/\s+/)
   const words=phrase.replace(/(臺灣|臺中市?|各縣市|縣市|各區|各行政區|世界|全球|各國|稻米|稻穀|水稻|高齡人口|人口老化|人口老齡化|產量|比例|占比|地圖|[12]\d{3}年?)/g,' $1 ')
     .trim().split(/\s+/).filter(Boolean)
   const aliases={'全球':'世界','各行政區':'各區','各縣市':'縣市','人口老齡化':'人口老化','水稻':'稻米','占比':'比例'}
   const expand=x=>x.replace(/全球|各行政區|各縣市|人口老齡化|水稻|占比/g,m=>aliases[m])
   if (words.length>1 && words.includes('地圖') && !maps) {
     maps=new Set()
     fetch('routes.json').then(r=>r.json()).then(routes=>{
       for(const [key,types] of Object.entries(routes)){
         if(['map','symbol','points','coordinates'].some(type=>types[type])) maps.add(key)
       }
       filter()
     }).catch(()=>{ /* Keep literal matches available offline. */ })
   }
   let n=0
   for(const [el,label] of items){
     let ok=(!topic.value||topic.value===el.dataset.topic)&&(!kind.value||kind.value===el.dataset.kind||kind.value==='chart'&&el.dataset.kind!=='source')
     if(ok && !exact.every(x=>label.includes(x))){
       const text=expand(label)
       ok=words.every(x=>x==='地圖' && words.length>1 ? maps.has(el.querySelector('small').textContent) :
         text.includes(expand(x).replace(/^([12]\d{3})年$/,'$1')))
     }
     el.hidden=!ok
     if(ok)n++
   }
   coreLink.href='core.html?q='+encodeURIComponent(q.value)
   get('count').textContent=n?'符合 '+n+' 張':'找不到符合資料，請縮短關鍵字或改選全部主題。'
 }
 const params=new URLSearchParams(location.search)
 kind.value=params.get('kind')||''
 topic.value=params.get('topic')||''
 q.oninput=topic.onchange=kind.onchange=()=>{
   for(const [name,value] of [['q',q.value],['kind',kind.value],['topic',topic.value]]){
     if(value)params.set(name,value)
     else params.delete(name)
   }
   history.replaceState(null,'',location.pathname+(params.size?'?'+params:'')+location.hash)
   filter()
 }
 filter()
}

function searchDirectory(q,topic,kind,original,norm){
 const count=get('count'),catalog=document.querySelector('.listing')
 const list=document.createElement('ul'),places=document.createElement('div')
 const archive=document.createElement('details')
 archive.innerHTML='<summary>展開原始目錄的全部資料卡（不套用篩選）</summary>'
 catalog.before(places,list,archive)
 archive.append(catalog)
 list.className='listing'
 places.className='find-places'
 let towns=[]
 const params=new URLSearchParams(location.search)
 const controls=document.createElement('div'),reset=document.createElement('button')
 const more=document.createElement('button'),status=document.createElement('small')
 controls.className='find-tools'
 reset.textContent='清除條件'
 more.className='find-more'
 count.before(controls)
 controls.append(count,reset)
 controls.after(status)
 list.after(more)
 status.textContent='正在載入核心資料庫…'
 const primary=document.createElement('optgroup')
 primary.label='教學主題'
 primary.append(...Array.from(topic.options).slice(1))
 topic.append(primary)
 const terms={'日本':'japan','東京':'tokyo','美國':'united states','邁阿密':'miami','倫敦':'london','英國':'united kingdom','澳洲':'australia','法國':'france','巴黎':'paris','達爾文':'darwin','印度':'india','中國':'china','巴西':'brazil','加拿大':'canada','德國':'germany','紐約':'new york','雪梨':'sydney','肯亞':'kenya'}
 const records=original.map(([el,label])=>({
   el,label,id:el.querySelector('small').textContent,topic:el.dataset.topic,
   kind:el.dataset.kind,chart:el.dataset.kind!=='source'
 }))
 let found=[],shown=0
 function card(r){
   if(r.el)return r.el.cloneNode(true)
   const item=document.createElement('li'),id=document.createElement('small')
   const link=document.createElement('a'),tag=document.createElement('span')
   id.textContent=r.id
   link.href='core.html?id='+encodeURIComponent(r.id)
   link.textContent=r.title
   tag.textContent=r.chart?'可下載 · 可畫圖':'可下載'
   tag.className='tag'
   item.append(id,link,tag)
   return item
 }
 function next(){
   const batch=found.slice(shown,shown+20).map(card)
   list.append(...batch)
   shown+=batch.length
   more.hidden=shown>=found.length
   more.textContent='顯示更多（已列出 '+shown+' / '+found.length+'）'
 }
 function update(){
   const phrase=norm(q.value.trim())
   const words=phrase.replace(/(臺灣|臺中市?|各縣市|縣市|各區|各行政區|世界|全球|各國|稻米|稻穀|水稻|高齡人口|人口老化|產量|比例|占比|地圖|氣溫|均溫|人口|[12]\d{3}年?)/g,' $1 ').split(/\s+/).filter(Boolean)
   const synonyms={'全球':'世界','各行政區':'各區','各縣市':'縣市','人口老齡化':'人口老化','水稻':'稻米','占比':'比例','高齡人口':'高齡','人口老化':'高齡','氣溫':'均溫'}
   const expand=x=>x.replace(/全球|各行政區|各縣市|人口老齡化|水稻|占比|高齡人口|人口老化|氣溫/g,m=>synonyms[m])
   const query=words.map(w=>expand(w.replace(/^([12]\d{3})年$/,'$1')))
   found=records.filter(r=>{
     if(topic.value&&topic.value!==r.topic)return false
     if(kind.value&&(kind.value==='chart'?!r.chart:r.kind!==kind.value))return false
     if(!phrase||r.label.includes(phrase))return true
     const text=r.expanded??=expand(r.label)
     return query.every(w=>text.includes(w)||(terms[w]&&text.includes(terms[w]))||(w==='地圖'&&query.length>1&&r.map))
   })
   places.replaceChildren()
   if(phrase&&!kind.value&&!topic.value){
     const place=phrase.replace(/高齡人口|人口老化|高齡|老化|遷移|人口|出生|死亡|扶養比|比例|占比|20(?:1[89]|2[0-5])年?|\s/g,'')
     const local=place.length>=2?towns.filter(([name])=>name.includes(place)):[]
     if(local.length&&local.length<=8){
       for(const [name,code] of local){
         const link=document.createElement('a')
         link.href='comparedata/'+code+'.html'
         link.textContent=name+'｜2018–2025 人口、老化與遷移 →'
         places.append(link)
       }
     }
   }
   // Pin familiar classroom examples only for an empty, unfiltered query.
   const starters=['C49','CL16','FARMRICEC','AGE2025','NAT016','TWA2025']
   const rank=r=>{
     if(!phrase&&!topic.value&&!kind.value&&starters.includes(r.id))return starters.indexOf(r.id)-6
     if(r.id.toLowerCase()===phrase)return 0
     if(r.kind==='source')return 4
     return r.label.includes(phrase)?1:r.chart?2:3
   }
   found.sort((a,b)=>rank(a)-rank(b))
   count.textContent=found.length?'找到 '+found.length.toLocaleString('zh-TW')+' 張資料卡':places.childElementCount?'找到鄉鎮歷年資料':'找不到資料，試試較短的關鍵字或清除條件。'
   reset.disabled=!(q.value||topic.value||kind.value)
   shown=0
   list.replaceChildren()
   next()
 }
 function change(){
   for(const [k,v] of [['q',q.value],['topic',topic.value],['kind',kind.value]]){
     if(v)params.set(k,v)
     else params.delete(k)
   }
   history.replaceState(null,'',location.pathname+(params.size?'?'+params:'')+location.hash)
   update()
 }
 kind.value=params.get('kind')||''
 topic.value=params.get('topic')||''
 q.oninput=topic.onchange=kind.onchange=change
 reset.onclick=()=>{q.value=kind.value=topic.value='';change();q.focus()}
 more.onclick=()=>{const last=shown;next();list.children[last]?.querySelector('a').focus()}
 update()
 fetch('find-core.json').then(r=>r.json()).then(({groups,rows,maps,towns:local})=>{
   towns=local||[]
   const core=document.createElement('optgroup')
   core.label='核心資料庫'
   for(const [key,name] of Object.entries(groups))core.append(new Option(name,'core-'+key))
   topic.append(core)
   topic.value=params.get('topic')||''
   const mapIds=new Set(maps)
   for(const r of records)r.map=mapIds.has(r.id)
   for(const [id,g,t,title,extra,chart,alias] of rows){
     const period=g==='climate'||g.startsWith('weather')?'1991–2020':''
     const display=[alias,title,period].filter(Boolean).join(' · ')
     records.push({id,title:display,label:norm([id,display,t,groups[g],extra].join(' ')),kind:'csv',
       chart,map:chart&&['ages','annual','taiwan','world'].includes(g),topic:'core-'+g})
   }
   status.textContent='含教學主題與核心資料。標示「來源連結」的資料需到原站查詢。'
   update()
 }).catch(()=>{status.textContent='核心資料庫暫時無法載入，目前只顯示教學主題資料。'})
}

// Enhance only teacher pages. Static HTML retains all links and source text.
function teacherLayout() {
 const card = location.pathname.includes('/data/') && document.querySelector('main > article.narrow')
 const curriculum = get('keyword') && get('matches')
 const handoff = get('handoff')
 if (get('home') || ['ai.html','quick.html'].includes(location.pathname.split('/').pop())) return
 const nav = document.querySelector('header nav')
 const brand = nav?.querySelector('.brand')
 const links = nav?.querySelector('.actions')
 if (!brand || !links) return
 const find = path => links.querySelector('a[href$="'+path+'"]')
 const primary = [find('directory.html'),find('curriculum.html'),find('charts.html')]
 const cta = find('handoff.html')
 if (!cta || !primary.every(Boolean)) return
 document.body.classList.add('teacher')
 nav.parentElement.classList.add('top')
 nav.className = 'wrap'
 brand.className = 'mark'
 const group = document.createElement('div')
 group.className = 'links'
 primary[2].textContent = '製圖'
 for (const link of primary) {
   if (link.pathname === location.pathname) link.setAttribute('aria-current','page')
   group.append(link.cloneNode(true))
 }
 const more = document.createElement('details')
 more.className = 'menu'
 more.innerHTML = '<summary aria-label="更多選單"><span>更多</span><svg aria-hidden="true" class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 5h18M3 12h18M3 19h18"/></svg></summary>'
 cta.className = 'cta'
 links.removeAttribute('class')
 links.prepend(...primary)
 for (const [path,label] of [['compare.html','跨年比較'],['atlas.html','界線與歷史地圖']]) {
   const a = document.createElement('a')
   a.href = new URL(path,brand.href)
   a.textContent = label
   links.insertBefore(a,find('ai.html'))
 }
 more.append(links)
 nav.append(group,more,cta)
 document.addEventListener('click', e => {
   if (!more.contains(e.target)) more.open = false
 })
 document.addEventListener('keydown', e => {
   if (more.open && e.key === 'Escape') {
     more.open = false
     more.querySelector('summary').focus()
   }
 })

 const title = document.querySelector('main h1')
 const intro = document.createElement('div')
 intro.className = 'page-head'
 if (card && card.querySelector('.trail')) {
   const handoffLink=card.querySelector('a[href*="handoff.html?table="]')
   if (handoffLink) {
     const start=document.createElement('div')
     start.className='card-start'
     const go=handoffLink.cloneNode(true)
     go.textContent='用這份資料提問與製圖'
     go.className='btn'
     start.append(go,' 已附數值，下一步可選圖、複製給 AI。')
     // The shortcut belongs below the title, before the technical options.
     const target=card.querySelector('p,details,section')
     target.before(start)
     cta.href=go.href
   }
   card.prepend(intro)
   intro.append(card.querySelector('.trail'),title)
   // Include the availability badge and its adjacent plain-text description.
   while (intro.nextSibling && !intro.nextSibling.matches?.('p,details,section,div,h2')) {
     intro.append(intro.nextSibling)
   }
 } else if (handoff) {
   handoff.prepend(intro)
   intro.append(handoff.querySelector('.kicker'),title,get('paths'))
   if(get('mapPick').value){
     get('firstTip').textContent='已帶入資料。先選地圖或圖表，系統會填入範例問題。也可以自行輸入問題。'
   }
   function openMethod(){
     const target=get(location.hash.slice(1))
     if(!target || !['manual','agent','fast','multi'].includes(target.id))return
     target.open=true
     target.scrollIntoView({block:'start'})
   }
   window.addEventListener('hashchange',openMethod)
   openMethod()
 } else {
   const filters = document.querySelector(curriculum ? 'main > .panel' : '.filters')
   if (!title)return
   if (!filters || filters.parentNode !== title.parentNode) {
     title.before(intro)
     intro.append(title)
     return
   }
   title.before(intro)
   while (intro.nextSibling && intro.nextSibling !== filters) intro.append(intro.nextSibling)
   intro.append(filters)
 }
}
teacherLayout()

if (!get('handoff') && !['ai.html','quick.html'].includes(location.pathname.split('/').pop()) &&
    (!get('home') || location.search)){
  import(new URL('teacher-guide.js',document.currentScript.src).href)
}
