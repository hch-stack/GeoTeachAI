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
  const main = [['directory.html','找資料'],['curriculum.html','依課綱找'],['charts.html','製圖'],['investigate.html','地理探究']]
  const links = element('div','links')
  links.append(...main.map(pair=>link(...pair)))
  const menu = element('details','menu')
  const panel = element('div','gt-menu')
  const toggle = element('summary','','更多')
  toggle.setAttribute('aria-label','更多選單')
  menu.append(toggle,panel)
  const groups = [
    ['常用',main],
    ['資料與查證',[['core.html','核心資料庫'],['external.html','原始資料來源'],['official/start.html','查官方原表'],['rank/index.html','查排名與缺值']]],
    ['地圖與分析',[['gis/index.html','下載地理圖層'],['atlas.html','界線與歷史地圖']]],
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
  const maps=sources.querySelector('a[href$="/maps/"]')
  extra.prepend(sources,info)
  intro.querySelector('p').textContent='輸入地名或主題，查來源、下載資料或畫地圖。'
  const shelf=shortcuts.parentElement
  shelf.querySelector('h2').textContent='更多資料與工具'
  const more=one('.moreplots')
  if(more)shelf.append(more)
  const groups=element('div','gt-groups')
  const existing=new Map([...shortcuts.querySelectorAll('a')].map(a=>[a.getAttribute('href'),a]))
  for(const [title,items] of [
    ['查資料與來源',[['shelf/','找現成圖與資料'],['core.html','核心資料庫'],['official/start.html','查官方原表'],['external.html','外部資料來源']]],
    ['看數值與比較',[['tables/index.html','直接讀數值'],['investigate.html','地理探究'],['rank/index.html','排名與缺值']]],
    ['地圖與圖層',[['gis/index.html','下載地理圖層'],['atlas.html','歷史地圖與衛星影像'],['curriculum.html?maps=1','依課綱找底圖']]],
    ['臺灣農業',[['crops.html','作物分布圖'],['agriculture.html','農業統計與農情查詢']]]
  ]){
    const col=element('section','')
    col.append(element('h3','',title))
    for(const [url,label] of items){
      const a=existing.get(url)||link(url,label)
      a.textContent=label
      col.append(a)
    }
    groups.append(col)
  }
  const archive=existing.get('comparedata/index.html')
  if(archive)extra.append(archive)
  shortcuts.before(groups)
  if(!shortcuts.childElementCount)shortcuts.remove()
  const world=shelf.querySelector('a[href="compare.html"]')
  if(world)extra.append(world)
  shelf.querySelector('.extras a[href="atlas.html"]')?.remove()
  const start=one('#entryURL')
  start.textContent=root.href
  tools.querySelector('p').replaceChildren('把網址和問題貼給 AI。站內資料不足時，請能連網的 AI 查找外部原表，和你討論後再製圖。',link('handoff.html','幫我整理提問 →'))
  if(maps)maps.textContent='數值與製圖連結'
  const samples=one('#home .row a[href="charts.html"]')
  if(samples)samples.hash='catalog'

}

// Search the existing text only. Keep every source URL and the original order.
function filterList(items,anchor,label){
  if(!anchor || !items.length)return
  const box=element('div','gt-filter')
  const field=element('input','')
  field.type='search'
  field.placeholder=label
  field.setAttribute('aria-label',label)
  const output=element('output','')
  output.setAttribute('aria-live','polite')
  box.append(field,output)
  anchor.before(box)
  const norm=s=>s.normalize('NFKC').toLowerCase().replaceAll('台','臺')
  const sections=[...anchor.parentElement.querySelectorAll(':scope > h2')].map(title=>{
    const children=[]
    for(let el=title.nextElementSibling;el&&el.tagName!=='H2';el=el.nextElementSibling){
      if(items.includes(el))children.push(el)
    }
    return {title,children}
  })
  const texts=items.map(item=>norm(item.textContent+' '+(item.dataset.keywords||'')))
  function apply(){
    const words=norm(field.value.trim()).split(/\s+/)
    let n=0
    items.forEach((item,i)=>{
      item.hidden=!words.every(w=>texts[i].includes(w))
      if(!item.hidden)n++
    })
    for(const {title,children} of sections){
      if(children.length)title.hidden=children.every(item=>item.hidden)
    }
    output.textContent=n?'符合 '+n+' 筆':'沒找到資料，請縮短關鍵字。'
  }
  field.addEventListener('input',apply)
  apply()
  if(anchor.matches('ul')&&items.length>20)batches(items,output)
}

function guide(){
  const main=one('main .narrow')
  if(!main)return
  const title=main.querySelector('h1')
  const groups=[]
  for(const child of [...main.children]){
    if(child.matches('h2'))groups.push([child,[]])
    else if(groups.length)groups.at(-1)[1].push(child)
  }
  const start=element('div','gt-ways')
  start.append(link('handoff.html','交給我的 AI'),link('read.html','精簡閱讀頁'),link('gis/start.txt','GIS 圖層清單'))
  const more=fold('完整索引、資料包與程式下載')
  const first=groups[0]?.[0]
  for(let x=title.nextElementSibling;x&&x!==first;){
    const next=x.nextElementSibling
    if(x.matches('p')&&x.querySelector('a')&&!x.id)more.append(x)
    x=next
  }
  title.after(start)
  const text=main.querySelector('pre#ai')
  if(text){
    const preview=fold('查看要複製的入口說明')
    text.before(preview)
    preview.append(text)
  }
  const summary=main.querySelector(':scope > p')
  if(summary?.textContent.includes('資料卡'))summary.prepend('本頁分層目錄涵蓋範圍 · ')
  const fallback=main.querySelector(':scope > section')
  if(fallback?.querySelector('h2')?.textContent.includes('讀不到')){
    const help=fold('AI 讀不到網頁時，改用這份範例')
    fallback.before(help)
    help.append(fallback)
  }
  if(first)first.before(more)
  else main.append(more)
  for(const [h,nodes] of groups){
    const d=fold(h.textContent)
    h.before(d)
    if(h.id)d.id=h.id
    h.remove()
    d.append(...nodes)
  }
}

function cardGuide(){
  const article=one('main article')
  if(!article)return
  const source=[...article.querySelectorAll('section')].find(s=>s.querySelector('h2')?.textContent==='來源與使用方式')
  const note=source?.querySelector('p')
  if(!note)return
  const box=element('div','gt-source')
  const routes=element('div','gt-ways')
  source.id ||= 'card-source'
  routes.append(link(location.pathname+location.search+'#'+source.id,'查來源與授權'))
  for(const [selector,id,label] of [['section','card-plots','選擇圖表'],['h2','card-values','查看數值']]){
    const target=[...article.children].find(el=>el.matches(selector)&&
      (selector==='section'?el.querySelector('h2')?.textContent==='用瀏覽器畫圖':el.textContent.startsWith('資料內容')))
    if(target){
      target.id ||= id
      routes.append(link(location.pathname+location.search+'#'+target.id,label))
    }
  }
  const head=article.querySelector('.page-head')
  if(!head)return
  box.append(element('b','','使用前先確認'),note,routes)
  head.after(box)
  const key=path.split('/').pop().replace(/\.html$/,'')
  const verification=link('guide/topics.html#quality','查看查證說明')
  box.prepend(verification)
  fetch(new URL('guide/quality.json',root)).then(r=>r.json()).then(q=>{
    const proof=q.evidence[key]
    if(!q.cards[key])return
    verification.textContent=q.legend[q.cards[key]]
    if(proof){
      verification.href=proof.source
      verification.append(proof.date?' · 查證日 '+proof.date:' · 查證日未記錄')
      if(proof.scope)verification.append(' · '+proof.scope)
      if(proof.version){
        verification.append(' · 原表版本 '+proof.version+' · '+proof.checks+' 個數值')
        box.append(link(q.wdi_audit,'世界銀行巡檢紀錄'))
      }
    }
  }).catch(()=>{})
  const report=article.querySelector('a[href*="forms.gle"],a[href*="participate.html"]')
  if(report?.parentElement.matches('article > p') && report.parentElement.childElementCount===1)article.append(report.parentElement)
}

function simplify(){
  const head=one('.page-head')
  if(path==='ai.html')guide()
  if(path==='compare.html')one('main h1')?.after(link('comparedata/index.html','查臺灣鄉鎮歷年人口或跨區比較 →','gt-related'))
  if(path==='agriculture.html')one('main h1')?.after(link('crops.html','依作物找分布圖 →','gt-related'))
  if(path.startsWith('topics/'))filterList([...document.querySelectorAll('.listing li')],one('.listing'),'在這個主題搜尋地名、年份或指標')
  if(path==='resources.html')filterList([...document.querySelectorAll('main > details')],one('main > h2'),'搜尋來源或資料名稱')
  if(path==='external.html'){
    const first=one('main > details')
    if(first)first.before(link('resources.html','更多自然與人文地理來源 →','gt-related'))
  }
  if(path==='atlas.html')one('#areas')?.after(link('gis/index.html','下載臺灣與世界界線、測站及河川圖層 →','gt-related'))
  if(path==='core.html')one('#browse h1')?.after(link('rank/index.html','查統計排名與缺值 →','gt-related'))
  if(path==='directory.html' && head){
    const links=head.querySelector('.find-links')
    if(links)head.append(fold('其他資料目錄',links))
  }
  if(path==='charts.html' && head){
    document.body.classList.add('map-center')
    const title=head.querySelector('h1')
    title.textContent='從現成資料找圖'
    title.id='catalog'
    const filters=head.querySelector('.filters')
    const examples=head.querySelector('.actions')
    const other=fold('範例與進階工具',examples)
    const tools=element('div','gt-ways')
    for(const [url,label] of [['official/start.html','依指標與年份查原表'],['core.html','核心資料庫'],['investigate.html','地理探究'],['atlas.html','界線與圖磚']])tools.append(link(url,label))
    other.append(tools)
    head.replaceChildren(title,filters,other)
    if(location.search||location.hash==='#catalog')title.scrollIntoView()
  }
  if(path==='curriculum.html' && head){
    const notes=[...head.querySelectorAll(':scope > a,:scope > p'),...document.querySelectorAll('main > p')]
    head.append(fold('課綱範圍與使用方式',...notes))
  }
  if(path==='handoff.html'){
    const skill=one('#geo-skill')
    const help=one('#handoff > h2')
    if(help?.textContent.includes('讀不到'))help.textContent='AI 讀不到資料？改用下方工具'
    const last=one('#handoff > section:last-of-type')
    if(skill && last && last!==skill){
      const advanced=fold('進階設定與其他使用方式')
      last.before(advanced)
      advanced.append(skill,last)
    }
    one('#handoff .kicker')?.remove()
  }
  if(path.startsWith('data/')){
    cardGuide()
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
    if(!panel)return
    const main=panel.parentElement
    main.classList.add('map-picker')
    one('main h1').textContent='選擇資料與圖層'
    const search=one('#lookup').form
    const results=one('#matches')
    const lookup=fold('用關鍵字快速找圖',search,results)
    lookup.className='map-lookup'
    lookup.open=!!search.querySelector('#lookup').value || !!results.childNodes.length
    new MutationObserver(()=>{if(results.childNodes.length)lookup.open=true}).observe(results,{childList:true})
    panel.prepend(lookup)
    const extras=fold('製圖連結與進階工具')
    const links=element('div','gt-ways')
    const more=one('#moreMaps')
    const row=more.parentElement
    links.append(more)
    row.remove()
    for(const anchor of main.querySelectorAll(':scope > a,:scope > .panel > a')){
      if(anchor.nextSibling?.nodeType===3 && anchor.nextSibling.textContent.trim()==='·')anchor.nextSibling.remove()
      if(!anchor.href.includes('blank.html')&&!anchor.href.includes('custom='))links.append(anchor)
      else anchor.remove()
    }
    extras.append(links)
    for(const item of main.querySelectorAll(':scope > details,:scope > p:last-child'))extras.append(item)
    main.append(extras)

  }
}

// Keep the full filtered list in the document for printing and deep links.
function batches(selector,status){
  const rows=Array.isArray(selector)?selector:[...document.querySelectorAll(selector)]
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

const custom=one('#studio') && new URLSearchParams(location.search).has('custom')
const picker=['stats.html','studio.html'].includes(path)
if(path==='charts.html'||picker||custom){
  const target=one(custom?'#studio h1':picker?'main h1':'.page-head')
  if(custom)one('#studio .trail')?.remove()
  one('.gt-nav .links a[href$="charts.html"]')?.setAttribute('aria-current','page')
  import('./map-navigation.js').then(m=>m.modeBar(target,custom?'./?custom=1#map':picker?'studio.html':null))
}
