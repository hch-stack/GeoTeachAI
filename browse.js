const get=id=>document.getElementById(id)
document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{
 const target=get(button.dataset.copy)
 // Add guidance to teaching prompts only. URLs and report drafts must remain verbatim.
 if(/^(msg$|ask-|guide-|topic[0-9]|ai$|compare$)/.test(target.id) && !target.dataset.sourcePolicy){
   target.prepend('站內不足或讀取受阻，主動搜尋政府、國際組織或研究機構原表。分列站內外來源與網址，核對年份、範圍、定義及單位，查證後先討論再製圖。替代須說明差異並經同意。無法查證明說，不猜數字。\n')
   target.dataset.sourcePolicy='1'
 }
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
 list.className='listing search-results'
 // Keep links inside the optional detail panel independent of the result link.
 list.addEventListener('click',event=>{
   if(event.target.closest('a, button, details') || window.getSelection()?.toString())return
   const row=event.target.closest('li')
   if(row && row.querySelector('a'))row.querySelector('a').click()
 })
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
   el,label:label+(el.querySelector('small').textContent==='C60'?' 氣象署 測站 常年均溫 臺北 高雄':''),id:el.querySelector('small').textContent,topic:el.dataset.topic,
   kind:el.dataset.kind,chart:el.dataset.kind!=='source'
 }))
 let found=[],shown=0,topics,quality,options=[]
 const context=document.createElement('aside')
 context.className='topic-note'
 list.before(context)
 kind.add(new Option('測站氣溫','stations'))
 function appendLink(parent,href,label){
   const a=document.createElement('a')
   a.href=href
   a.textContent=label
   parent.append(a)
 }
 function guidance(term,lesson){
   context.replaceChildren()
   if(lesson){
     appendLink(context,'curriculum.html?keyword='+encodeURIComponent(lesson.code),lesson.stage+' · '+lesson.topic+'｜看課綱與資料限制')
   }
   if(!term)return
   context.append(term.note)
   for(const [label,url] of term.links)appendLink(context,url,label+' ↗')
   for(const key of term.layers){
     const layer=topics.layers[key]
     appendLink(context,layer.url,layer.title+'（圖層）')
   }
   const info=document.createElement('details')
   const title=document.createElement('summary')
   title.textContent='怎麼分析？看相關主題與課綱'
   info.append(title,term.method)
   for(const key of term.layers)info.append(' '+topics.layers[key].limit)
   const related=document.createElement('div')
   for(const word of term.related)appendLink(related,'?q='+encodeURIComponent(word),word)
   info.append(related)
   if(term.lessons.length){
     info.append('共用資料卡的課綱（請確認適用範圍）')
     for(const code of term.lessons)appendLink(info,'curriculum.html?keyword='+encodeURIComponent(code),code)
   }
   context.append(info)
 }
 // Late vocabulary, quality and core responses re-sort the list. Reuse open
 // panels (including a pending fetch) instead of discarding a reader's choice.
 const openPanels=new Map()
 function describe(r){
   const item=card(r)
   const grade=quality?.cards[r.id],proof=quality?.evidence[r.id]
   const text={B:'已對照原表（限核對範圍）',C:'僅檢查檔案與列數',D:'僅來源，未核對數值',E:'須連線查詢'}
   const note=document.createElement('span')
   note.className='data-check'
   note.textContent=text[grade]||'查證狀態未載入'
   if(r.id==='G-WB5104')note.textContent='另有長期平均值製圖節錄，非單年實測'
   if(proof)note.append(proof.date?' · 查證日 '+proof.date:' · 查證日未記錄')
   if(proof?.scope)note.append(' · '+proof.scope)
   item.querySelector('a').append(note)
   if(openPanels.has(r.id)){
     item.querySelector('a').after(openPanels.get(r.id))
     return item
   }
   const panel=document.createElement('details'),summary=document.createElement('summary')
   panel.className='shelf-choice'
   panel.dataset.card=r.id
   summary.textContent='選圖與查證'
   panel.append(summary)
   item.querySelector('a').after(panel)
   panel.ontoggle=async()=>{
     if(!panel.open||panel.dataset.loading)return
     panel.dataset.loading='1'
     const content=document.createElement('div')
     panel.append(content)
     content.textContent='讀取中…'
     try{
       const response=await fetch('shelf/item/'+encodeURIComponent(r.id)+'.json')
       if(!response.ok)throw Error()
       const d=await response.json()
       if(d.id!==r.id)throw Error()
       const local=url=>url.replace('https://hch-stack.github.io/GeoTeachAI/','')
       function line(text){
         const p=document.createElement('p')
         p.textContent=text
         content.append(p)
         return p
       }
       content.replaceChildren()
       line(d.recommend.method)
       const actions=line('')
       d.ready.forEach((url,i)=>appendLink(actions,local(url),i?'黑白圖':'彩色圖'))
       for(const e of d.editions||[]){
         const files=line(e.title+'　')
         appendLink(files,local(e.svg),'彩色圖')
         appendLink(files,local(e.bw),'黑白圖')
       }
       if(d.county_links)appendLink(actions,'explore/'+d.period+'.html','只畫一個縣市')
       if(d.settings.charts.length)appendLink(actions,local(d.settings.charts[0].url),d.settings.charts[0].title)
       else if(Object.keys(d.settings.plots).length)appendLink(actions,local(d.page),'選擇指標與製圖')
       else if(d.settings.maps.length)appendLink(actions,local(d.settings.maps[0].url),d.settings.maps[0].title)
       line(d.limit)
       const refs=line('查證　')
       d.sources.forEach((url,i)=>{
         const field={'77132':'年底人口與年齡','131138':'出生與死亡','77140':'出生與死亡','77144':'戶籍遷移'}[url.split('/').pop()]
         appendLink(refs,url,field||'來源 '+(i+1))
       })
       if(d.quality.proof)appendLink(refs,local(d.quality.proof.source),'對照紀錄')
       if(d.recommend.related.length){
         const next=line('延伸比較　')
         for(const other of d.recommend.related)appendLink(next,'directory.html?q='+encodeURIComponent(other.id),other.title)
       }
       if(Object.keys(d.recommend.layers).length){
         const layers=line('可參考的圖層　')
         for(const [label,url] of Object.entries(d.recommend.layers))appendLink(layers,local(url),label)
         line('先確認範圍與比例尺，選錄資料未涵蓋所有地物。')
       }
       if(d.recommend.options?.length){
         const choices=document.createElement('details'),title=document.createElement('summary')
         title.textContent='可用圖表與限制'
         choices.append(title)
         for(const opt of d.recommend.options){
           const row=document.createElement('p')
           appendLink(row,local(opt.url),opt.title)
           row.append(' '+opt.use+opt.limit)
           choices.append(row)
         }
         content.append(choices)
       }
       if(d.recommend.references?.length){
         const choices=document.createElement('details'),title=document.createElement('summary')
         title.textContent='相關原表與比較方式'
         choices.append(title)
         for(const ref of d.recommend.references){
           const row=document.createElement('p')
           appendLink(row,local(ref.url),ref.title)
           row.append(' '+ref.note)
           choices.append(row)
         }
         content.append(choices)
       }
       if(d.candidate){
         const alt=line('待核對的線索　')
         appendLink(alt,d.candidate.url,d.candidate.provider)
         line(d.candidate.scope+' '+d.candidate.origin_status+'。請勿直接代填。')
       }
     }catch{
       content.textContent='暫時無法載入建議，請開啟上方資料卡查閱原始來源。'
       panel.addEventListener('toggle',()=>content.remove(),{once:true})
       delete panel.dataset.loading
     }
   }
   return item
 }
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
   const batch=found.slice(shown,shown+20).map(describe)
   list.append(...batch)
   shown+=batch.length
   more.hidden=shown>=found.length
   more.textContent='顯示更多（已列出 '+shown+' / '+found.length+'）'
 }
 function update(){
   const phrase=norm(q.value.trim())
   const lesson=topics?.lessonsByCode.get(phrase)
   const pair=topics?.aliases.find(([name])=>name===phrase||
     (phrase.includes(name)&&/^(?:(?:臺灣|各縣市|世界|全球|地圖|20[0-9]{2}年?)\s*)+$/.test(phrase.replace(name,'').trim())))
   const term=pair?.[1]
   const matches=new Set(lesson?.cards||term?.cards)
   const remainder=pair?phrase.replace(pair[0],'').trim():phrase
   const words=remainder.replace(/(臺灣|臺中市?|各縣市|縣市|各區|各行政區|世界|全球|各國|稻米|稻穀|水稻|高齡人口|人口老化|產量|比例|占比|地圖|氣溫|均溫|人口|[12]\d{3}年?)/g,' $1 ').split(/\s+/).filter(Boolean)
   const synonyms={'全球':'世界','各行政區':'各區','各縣市':'縣市','人口老齡化':'人口老化','水稻':'稻米','占比':'比例','高齡人口':'高齡','人口老化':'高齡','氣溫':'均溫'}
   const expand=x=>x.replace(/全球|各行政區|各縣市|人口老齡化|水稻|占比|高齡人口|人口老化|氣溫/g,m=>synonyms[m])
   const query=words.map(w=>expand(w.replace(/^([12]\d{3})年$/,'$1')))
   found=records.filter(r=>{
     if(topic.value&&topic.value!==r.topic)return false
     if(kind.value&&(kind.value==='stations'?!r.station:kind.value==='chart'?!r.chart:r.kind!==kind.value))return false
     if(lesson)return matches.has(r.id)
     if(!phrase||r.id.toLowerCase()===phrase)return true
     if(!term&&r.label.includes(phrase))return true
     const equivalent=term?.term==='人口老化' && (r.label.includes('高齡')||r.label.includes('人口老化'))
     if(term&&!equivalent&&!matches.has(r.id)&&![term.term,...term.aliases].some(w=>norm(w).length<=3&&/^[a-z]+$/.test(norm(w))?false:r.label.includes(norm(w))))return false
     const text=(r.expanded??=expand(r.label))+(matches.has(r.id)&&term?.region?' '+term.region:'')
     return query.every(w=>text.includes(w)||(terms[w]&&text.includes(terms[w]))||(w==='地圖'&&(term||query.length>1)&&r.map))
   })
   guidance(term,lesson)
   const wordsOnly=phrase.replace(/\s/g,'')
   const tips=(!lesson&&!topic.value&&!kind.value&&wordsOnly)
     ?options.filter(r=>r.match.every(g=>g.some(w=>wordsOnly.includes(w))))
       .filter(r=>r.id!=='adm1'||!wordsOnly.includes('越南')).slice(0,2):[]
   for(const r of tips){
     const row=document.createElement('p')
     appendLink(row,r.url.replace('https://hch-stack.github.io/GeoTeachAI/',''),r.title)
     row.append(' '+r.use+r.limit)
     const exact=r.figures?.find(v=>wordsOnly.includes(v.place.slice(0,2)))
     if(exact){
       appendLink(row,exact.svg.replace('https://hch-stack.github.io/GeoTeachAI/',''),exact.place+'彩色圖')
       appendLink(row,exact.bw.replace('https://hch-stack.github.io/GeoTeachAI/',''),exact.place+'黑白圖')
     }
     context.append(row)
   }
   places.replaceChildren()
   if(phrase&&!kind.value&&!topic.value){
     const place=phrase.replace(/出生登記人數|出生登記|各行政區|各區|人數|年底|高齡人口|人口老化|高齡|老化|遷移|人口|出生|死亡|扶養比|比例|占比|20(?:1[89]|2[0-5])年?|\s/g,'')
     const local=place.length>=2?towns.filter(([name])=>name.includes(place)):[]
     const county=towns.find(([name])=>name.slice(0,3)===place)?.[0].slice(0,3)
     const year=phrase.match(/(?:19|20)\d{2}/)?.[0]
     if(county&&(!year||(+year>=2018&&+year<=2025))){
       appendLink(places,'explore/'+(year||2025)+'-'+county+'.html',county+'各區｜'+(year||2025)+' 年人口、出生與遷移製圖 →')
     }else if(local.length&&local.length<=8){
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
     if(r.kind==='source')return matches.has(r.id)?4:5
     if(matches.has(r.id))return 0.5
     return r.label.includes(phrase)?1:r.chart?2:3
   }
   found.sort((a,b)=>rank(a)-rank(b))
   count.textContent=found.length?'找到 '+found.length.toLocaleString('zh-TW')+' 張資料卡':places.childElementCount?'找到鄉鎮歷年資料':lesson&&!lesson.cards.length?'已找到課綱，這條學習內容尚無對應資料卡':term||lesson?'目前條件下沒有相符的資料卡':'找不到資料，試試較短的關鍵字或清除條件。'
   if(!found.length&&tips.length)count.textContent='沒有完全符合的資料卡，以下是相關資料與限制。'
   else if(!found.length&&!term&&!lesson&&!places.childElementCount){
     appendLink(context,'shelf/index.html','改查現成圖與資料')
     appendLink(context,'guide/topics.html','瀏覽教學用語與來源')
     appendLink(context,'curriculum.html','改依課綱找')
   }
   reset.disabled=!(q.value||topic.value||kind.value)
   const previous=shown
   openPanels.clear()
   for(const box of list.querySelectorAll('.shelf-choice[open]'))openPanels.set(box.dataset.card,box)
   shown=0
   list.replaceChildren()
   next()
   while(openPanels.size&&shown<previous&&shown<found.length)next()
   openPanels.clear()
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
 const optional=path=>fetch(path).then(r=>r.json()).catch(()=>null)
 optional('shelf/alternatives.json').then(data=>{if(data?.items){options=data.items;update()}})
 optional('guide/quality.json').then(data=>{quality=data;update()})
 optional('guide/topics.json').then(data=>{
   if(!data)return
   data.aliases=data.terms.flatMap(t=>[t.term,...t.aliases].map(w=>[norm(w),t])).sort((a,b)=>b[0].length-a[0].length)
   data.lessonsByCode=new Map()
   for(const [code,lesson] of Object.entries(data.lessons)){
     for(const name of [code,lesson.alias])data.lessonsByCode.set(norm(name),{code,...lesson})
   }
   topics=data
   update()
 })
 Promise.all([fetch('find-core.json').then(r=>r.json()),optional('place-names.json')]).then(([{groups,rows,maps,nonmaps=[],towns:local},names])=>{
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
     const station=['climate','baseline'].includes(g)
     const place=station&&names?[names.regions[t],names.stations[id]].filter(Boolean).join('・'):''
     const display=[place,alias,title,period].filter(Boolean).join(' · ')
     records.push({id,station,title:display,label:norm([id,display,t,groups[g],extra].join(' ')),kind:'csv',
       chart,map:chart&&!nonmaps.includes(id)&&['ages','annual','taiwan','world'].includes(g),topic:'core-'+g})
   }
   const total=type=>records.filter(r=>r.kind===type).length.toLocaleString('zh-TW')
   status.textContent='全庫有數值 '+total('csv')+' 張（含測站氣溫 '+records.filter(r=>r.station).length.toLocaleString('zh-TW')+' 張） · 僅來源 '+total('source')+' 張 · 即時查詢 '+total('live')+' 張　'
   appendLink(status,'guide/topics.html#quality','查證說明')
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
 const cta = find('handoff.html')
 if (!cta) return
 cta.className='cta'
 document.body.classList.add('teacher')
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

const teacherBase = document.currentScript.src
if (!get('home') || location.search) {
  import(new URL('teacher-guide.js',teacherBase).href)
} else import(new URL('teacher-layout.js',teacherBase).href)
