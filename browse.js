const get=id=>document.getElementById(id)
document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{
 const target=get(button.dataset.copy)
 try{await navigator.clipboard.writeText(target.textContent);button.textContent=button.id==='copyDraft'?'已複製，請貼到 Google 表單':'已複製，請貼到 AI 對話'}
 catch{const d=target.closest('details');if(d)d.open=true;target.hidden=false;window.getSelection().selectAllChildren(target);button.textContent='請手動複製反白內容'}
})
if(get('search')){
 const q=get('search'),topic=get('topic'),kind=get('kind')
 q.value=new URLSearchParams(location.search).get('q')||''
 const norm=x=>x.toLowerCase().replaceAll('台','臺')
 const items=[...document.querySelectorAll('[data-topic]')].map(el=>[el,norm(el.textContent+" "+el.dataset.keywords)])
 function filter(){let n=0
 for(const [el,label] of items){
 const ok=(!topic.value||topic.value===el.dataset.topic)&&(!kind.value||kind.value===el.dataset.kind||kind.value==='chart'&&el.dataset.kind!=='source')&&norm(q.value.trim()).split(/\s+/).every(x=>label.includes(x))
 el.hidden=!ok;if(ok)n++}
 get('count').textContent=n?'符合 '+n+' 張':'找不到符合資料，請縮短關鍵字或改選全部主題。'}
 kind.value=new URLSearchParams(location.search).get('kind')||''
 q.oninput=topic.onchange=kind.onchange=filter;filter()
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
 } else {
   const filters = document.querySelector(curriculum ? 'main > .panel' : '.filters')
   if (!filters || filters.parentNode !== title.parentNode) return
   title.before(intro)
   while (intro.nextSibling && intro.nextSibling !== filters) intro.append(intro.nextSibling)
   intro.append(filters)
 }
}
teacherLayout()
