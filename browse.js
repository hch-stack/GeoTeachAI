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
 const coreLink=document.createElement('a')
 coreLink.textContent='在核心資料庫查詢同一主題 →'
 get('count').after(coreLink)
 const items=[...document.querySelectorAll('[data-topic]')].map(el=>[el,norm(el.textContent+" "+el.dataset.keywords)])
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

// Enhance only teacher pages. Static HTML retains all links and source text.
function teacherLayout() {
 const card = location.pathname.includes('/data/') && document.querySelector('main > article.narrow')
 const curriculum = get('keyword') && get('matches')
 const handoff = get('handoff')
 if (!(card || curriculum || handoff || get('search'))) return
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
   const quick = title.nextElementSibling
   const resources = quick.nextElementSibling
   const help = document.createElement('details')
   help.innerHTML = '<summary>更多資料入口與使用提示</summary>'
   resources.before(help)
   help.append(resources)
   handoff.prepend(intro)
   intro.append(handoff.querySelector('.kicker'),title,quick)
   // The bare entry URL cannot carry a selected table or a teacher's question.
   if (get('mapPick').value && get('firstTip') && !location.hash) {
     intro.append(get('firstTip'))
     help.querySelector('summary').after(quick)
     help.querySelector('summary').textContent='只複製入口網址（不含表格）與其他資料入口'
     intro.after(get('prepare'))
   }
 } else {
   const filters = document.querySelector(curriculum ? 'main > .panel' : '.filters')
   if (!filters || filters.parentNode !== title.parentNode) return
   title.before(intro)
   while (intro.nextSibling && intro.nextSibling !== filters) intro.append(intro.nextSibling)
   intro.append(filters)
 }
}
teacherLayout()
