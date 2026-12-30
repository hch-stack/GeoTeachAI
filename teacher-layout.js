// Enhance the reader view only. No fetched data or generated HTML is replaced.
const root = new URL('./', import.meta.url)
const path = location.pathname.slice(root.pathname.length)
const one = selector => document.querySelector(selector)
function element(tag, className, text) {
  const el = document.createElement(tag)
  el.className = className
  if (text) el.textContent = text
  return el
}
function link(path, text, className = '') {
  const a = element('a',className,text)
  a.href = new URL(path,root)
  if (className!=='mark' && a.pathname === location.pathname && !a.search && !a.hash) a.setAttribute('aria-current','page')
  return a
}
function fold(label, ...items) {
  const d = element('details','gt-fold')
  d.append(element('summary','',label),...items)
  return d
}

function navigation(){
  let header = one('body > header')
  if(!header && path !== 'resources.html') return
  if(!header){
    header=element('header','')
    document.body.prepend(header)
  }
  const old = header.querySelector('.cta')
  if(one('#ai-tools')){
    const catalog=element('div','shortcuts')
    catalog.append(...header.querySelectorAll('a[href*="/map-finder/"],a[href$="/studio/"]'))
    one('#ai-tools').append(catalog)
  }
  const nav = element('nav','wrap')
  nav.setAttribute('aria-label','主要選單')
  const brand = link('./','GeoTeachAI','mark')
  const icon = element('img','')
  icon.src = new URL('logo.svg',root)
  icon.alt = ''
  brand.prepend(icon)
  brand.append(element('small','','地理教學 AI'))
  const main = [['directory.html','找資料'],['curriculum.html','依課綱找'],['charts.html','製圖']]
  const links = element('div','links')
  links.append(...main.map(pair=>link(...pair)))
  const menu = element('details','menu')
  const panel = element('div','gt-menu')
  const toggle = element('summary','','更多')
  toggle.setAttribute('aria-label','更多選單')
  menu.append(toggle,panel)
  const groups = [
    ['常用',main],
    ['資料',[['core.html','核心資料庫'],['atlas.html','界線與歷史地圖'],['external.html','外部資料來源']]],
    ['製圖',[['official/start.html','用中文描述地圖'],['studio.html','地理製圖工坊'],['stats.html','統計地圖'],['blank.html','空白底圖'],['./?custom=1#map','自備 Excel、CSV'],['compare.html','跨年比較'],['spatial/explore.html','空間分析']]],
    ['協助',[['./#ai-tools','AI 使用方式'],['ai.html','AI 與程式入口'],['https://forms.gle/mjpzQpvxg2ZSvfqYA','回報問題']]]
  ]
  for(const [title,items] of groups){
    const section=element('section','')
    section.append(element('b','',title),...items.map(pair=>link(...pair)))
    panel.append(section)
  }
  const cta=link(old?.href || 'handoff.html','交給我的 AI','cta')
  nav.append(brand,links,menu,cta)
  // Use the route that passed the chart validator, never forward uploads or arbitrary URL text.
  const studio=one('#studio')
  if(studio){
    const sync=()=>{
      const params=new URLSearchParams(studio.dataset.chartQuery)
      const card=params.get('id')
      if(!card)return
      const dest=new URL('handoff.html',root)
      dest.searchParams.set('table',card)
      dest.searchParams.set('plot',params.toString())
      cta.href=dest.href
    }
    new MutationObserver(sync).observe(studio,{attributes:true,attributeFilter:['data-chart-query']})
    sync()
  }
  header.classList.add('top','gt-nav')
  header.replaceChildren(nav)
  document.addEventListener('click',e=>{if(!menu.contains(e.target)||e.target.closest('a')) menu.open=false})
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape' && menu.open){menu.open=false;toggle.focus()}
  })
  header.addEventListener('focusout',e=>{if(e.relatedTarget && !menu.contains(e.relatedTarget))menu.open=false})
}

function home(){
  const intro=one('#home .intro')
  const tools=one('#ai-tools')
  const shortcuts=one('#home .shelves .shortcuts')
  const info=one('.intro details')
  if(!intro || !tools || !shortcuts || !info)return
  const extra = fold('AI 讀取與製圖索引',...Array.from(tools.children).slice(2))
  tools.append(extra)
  const sources=element('div','shortcuts')
  sources.append(...intro.querySelectorAll('p a'))
  extra.prepend(sources,info)
  intro.querySelector('p').textContent='輸入地名或主題，查來源、下載資料或畫地圖。'
  const shelf=shortcuts.parentElement
  shelf.querySelector('h2').textContent='更多資料與工具'
  const more=one('.moreplots')
  if(more)shelf.append(more)
  const start=one('#entryURL')
  start.textContent=root.href
  tools.querySelector('p').replaceChildren('複製首頁網址，貼給 AI 並說明地區、年份和想比較的資料。',link('handoff.html','幫我整理提問 →'))
  const way=one('.way[href="studio.html"]')
  if(way){
    way.href=new URL('official/start.html',root)
    way.querySelector('h3').textContent='用中文畫地圖'
    way.querySelector('small').textContent='說明地區、年份和指標'
  }
  shortcuts.prepend(link('studio.html','地理製圖工坊'))
  shortcuts.append(link('curriculum.html?maps=1','依課綱找底圖'))
}

function simplify(){
  const head=one('.page-head')
  if(path==='directory.html' && head){
    const links=head.querySelector('.find-links')
    if(links)head.append(fold('其他資料目錄',links))
  }
  if(path==='charts.html' && head){
    const examples=[...head.querySelectorAll(':scope > p,:scope > .actions,:scope > br')]
    const ways=element('div','gt-ways')
    ways.append(link('official/start.html','用中文畫地圖'),link('studio.html','自己選底圖與圖層'),link('./?custom=1#map','上傳試算表'))
    head.querySelector('h1').after(ways)
    head.append(fold('其他工具與範例',...examples))
  }
  if(path==='curriculum.html' && head){
    const notes=[...head.querySelectorAll(':scope > a,:scope > p'),...document.querySelectorAll('main > p')]
    head.append(fold('課綱範圍與使用方式',...notes))
  }
  if(path==='handoff.html'){
    const skill=one('#geo-skill')
    const last=one('#handoff > section:last-of-type')
    if(skill && last && last!==skill){
      const advanced=fold('進階設定與其他使用方式')
      last.before(advanced)
      advanced.append(skill,last)
    }
    one('#handoff .kicker')?.remove()
  }
  if(path.startsWith('data/')){
    const start=one('.card-start')
    if(start){
      const article=start.parentElement
      const copy=article.querySelector('section.panel')
      if(copy?.querySelector('h2')?.textContent.includes('貼給 AI')){
        const d=fold('直接複製資料與提問')
        copy.before(d)
        d.append(copy)
      }
      const duplicate=article.querySelector('p > a[href*="handoff.html?table="]')
      if(duplicate && duplicate.href===start.querySelector('a').href){
        const row=duplicate.parentElement
        duplicate.remove()
        if(!row.textContent.trim())row.remove()
        else article.querySelector('.gt-fold')?.append(row)
      }
    }
  }
  if(['studio.html','stats.html'].includes(path)){
    const panel=one('main > .panel')
    const inspect=one('main > details')
    if(panel && inspect)panel.after(inspect)
    const related=element('div','gt-ways')
    const more=fold('更多製圖方式',related)
    for(const anchor of document.querySelectorAll('main > a, main > .panel > a')){
      if(anchor.nextSibling?.nodeType===3 && anchor.nextSibling.textContent.trim()==='·')anchor.nextSibling.remove()
      related.append(anchor)
    }
    related.append(link('official/start.html','用中文描述地圖'))
    if(panel)panel.after(more)
  }
}

// Keep the full filtered list in the document for printing and deep links.
function batches(selector,status){
  const rows=[...document.querySelectorAll(selector)]
  if(!rows.length || !status)return
  const button=element('button','find-more','顯示更多')
  button.type='button'
  const end=rows.at(-1)
  if(end.parentElement.matches('ul,ol'))end.parentElement.after(button)
  else end.after(button)
  let limit=20
  function show(){
    const filtered=rows.filter(r=>!r.hidden)
    filtered.forEach((r,i)=>r.classList.toggle('gt-later',i>=limit && !r.open))
    button.hidden=filtered.length<=limit
    button.textContent='顯示更多（已列出 '+Math.min(filtered.length,limit)+' / '+filtered.length+'）'
  }
  button.onclick=()=>{
    const next=rows.find(r=>!r.hidden && r.classList.contains('gt-later'))
    limit+=20
    show()
    const target=next?.querySelector('summary,a')
    if(target)target.focus({preventScroll:true})
  }
  new MutationObserver(()=>{limit=20;show()}).observe(status,{childList:true})
  show()
}
function reveal(){
  if(!location.hash)return
  let id
  try{id=decodeURIComponent(location.hash.slice(1))}catch{return}
  const target=document.getElementById(id)
  if(!target)return
  let changed=false
  for(let el=target;el;el=el.parentElement){
    if(el.classList.contains('gt-later')){el.classList.remove('gt-later');changed=true}
    if(el.localName==='details'&&!el.open){el.open=true;changed=true}
  }
  if(changed)target.scrollIntoView()
}
navigation()
if(one('#home'))home()
else simplify()
if(path==='charts.html')batches('.listing [data-topic]',one('#count'))
if(path==='curriculum.html')batches('.lesson',one('#matches'))
window.addEventListener('hashchange',reveal)
reveal()
