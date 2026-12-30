'use strict'
// Deliberately accept a limited grammar. Unconsumed text must block generation.
const examParser8=typeof module!=='undefined'?require('./links.js'):examArgs
const grade8=['小五','小六','國一','國二','國三','高一','高二','高三']
const num8=n=>/^\d+$/.test(n)?Number(n):'〇一二三四五六七八九十'.indexOf(n.replace('兩','二'))
const norm8=s=>s.normalize('NFKC').replaceAll('台','臺').replace(/\s+/g,'')
const site8='https://hch-stack.github.io/GeoTeachAI/exam.html'
const inquiry8=new URL('inquiry.html',site8).href
const layers8={
 tw:['臺灣地形、河川、人口密度與地震','臺灣地形、河川、人口密度和地震','臺灣地形、河川、人口密度、地震','山地、河川與人口分布','臺灣地形、河川、人口與地震','臺灣地形河川和人口密度','臺灣地形河川與人口密度','臺灣地形、河川和人口密度','臺灣地形、河川與人口密度'],
 agriculture:['世界可耕地占比','可耕地占比','世界可耕地佔比','世界農業·可耕地占比','農業'],
 industry:['世界製造業占GDP','世界製造業佔GDP','製造業占GDP','世界工業·製造業占GDP','工業'],
 trade:['世界貿易占GDP','世界貿易佔GDP','貿易占GDP','世界貿易·貿易占GDP','貿易'],
 transport:['世界港口貨櫃量','港口貨櫃量','世界運輸·貨櫃港口運量','世界貨櫃港口運量','貨櫃港口運量','交通運輸','運輸'],
 population:['世界都市人口年成長率','都市人口年成長率','世界人口·都市人口年成長率','人口']
}
const aliases8={
 lake:['世界湖泊'],tw_ranges:['臺灣五大山脈','山脈','臺灣山脈'],tw_rivers:['臺灣河川','臺灣河流'],landforms:['世界地形','地形區'],
 plates:['板塊','板塊界線'],currents:['洋流','世界洋流'],climate:['氣候與植被'],wind:['風系'],
 monthly:['氣候圖'],profile:['剖面','地形剖面','等高線剖面'],zones:['氣候帶'],potential:['典型植被','植被推論'],
 river:['世界河流'],shore:['海岸地標'],plain:['臺灣平原'],basin:['臺灣盆地'],hill:['臺灣丘陵']
}
function request8(raw,courses,banks){
 let rest=norm8(raw)
  .replace(/指定氣候圖/g,'氣候圖')
  .replace(/([一二兩三四五六七八九十0-9]+)張氣候圖/g,'氣候圖$1張')
  .replace(/每卷只考([^,。]+?)([一二兩三四五六七八九十0-9]+)題/g,(_,name,n)=>{
   const kinds=Object.values(banks).filter(b=>Object.values(b.items).some(d=>d.name===name))
   if(kinds.length!==1)throw Error('請標明主題並核對限定地名。')
   return kinds[0].title+n+'題限'+name
  })
 if(!rest||rest.length>500)throw Error('請輸入 1 至 500 字的組卷需求。')
 const options=new URLSearchParams(),counts=new Map(),pools=new Map()
 const subjects=Object.entries(banks).flatMap(([k,b])=>[b.title,...aliases8[k]||[]].map(label=>[norm8(label),k])).sort((a,b)=>b[0].length-a[0].length)
 const topic=s=>subjects.find(([label])=>s.startsWith(label))
 function set(k,v){
  if(options.has(k)&&options.get(k)!==String(v))throw Error('同一項設定有兩種要求，請核對年級、卷別、色彩、難度或題數。')
  options.set(k,v)
 }
 function take(re){
  const m=rest.match(re)
  if(m)rest=rest.slice(m[0].length)
  return m
 }
 function limit(k){
  const ids=[]
  do{
   const entries=Object.entries(banks[k].items).map(([id,d])=>[id,norm8(k==='climate'?d.source:d.name)])
   const found=entries.filter(([,name])=>rest.startsWith(name)).sort((a,b)=>b[1].length-a[1].length)
   if(!found.length||found[1]?.[1]===found[0][1])throw Error(banks[k].title+'的地名找不到或有重名。請用完整名稱，或到組卷頁勾選。')
   ids.push(found[0][0])
   rest=rest.slice(found[0][1].length)
   }while(take(/^、/)||(/^[和與及]/.test(rest)&&Object.values(banks[k].items).some(d=>rest.slice(1).startsWith(norm8(k==='climate'?d.source:d.name)))&&take(/^[和與及]/)))
  pools.set(k,ids)
 }
 const controls=[
  [/^(?:甲乙卷|甲乙(?=不重複)|甲、乙卷|兩卷|兩份考卷|雙卷|AB卷)/,'pair','1'],
  [/^(?:單卷|一卷|只要甲卷|只出甲卷)/,'pair','0'],
  [/^(?:題點|地名)?(?:完全|絕對)?(?:完全不同|不可重複|不得重複|不重複|不能重複)/,'disjoint','1'],
  [/^(?:可重複|允許重複)/,'disjoint','0'],
  [/^黑白(?:印刷)?/,'style','bw'],[/^彩色/,'style','color'],
  [/^(?:入門|簡單|基礎)(?:級)?/,'level','easy'],[/^(?:標準|中等|普通)(?:級)?/,'level','normal'],[/^(?:挑戰|困難|進階)(?:級)?/,'level','hard']
 ]
 while(rest){
  if(take(/^(?:[,。;:]+|請|幫我|給我|我要|我想要|我想|想用|想要|想做|製作|設計|一份|一張|出一份|填圖考卷|填圖練習|填圖|地理考卷|考卷|難度|學生|用|做|的|出|考)/))continue
  let m=take(/^(?:國小|小)(五|六|5|6)(?:年級)?/)||take(/^(?:國中|國)(一|二|三|[123])(?:年級)?/)||take(/^(?:高中|高)(一|二|三|[123])(?:年級)?/)
  if(m){set('grade',num8(m[1])+(m[0].includes('小')?0:m[0].includes('高')?9:6));continue}
  m=take(/^(?:國中(?=[789七八九]))?(\d+|十一|十二|[五六七八九十])年級/)
  if(m){set('grade',m[1]==='十一'?11:m[1]==='十二'?12:num8(m[1]));continue}
  const field=controls.find(([re])=>take(re))
  if(field){set(field[1],field[2]);continue}
  const layer=Object.entries(layers8).find(([,names])=>names.some(name=>rest.startsWith(name)))
  if(layer){
   set('topic',layer[0])
   rest=rest.slice(layer[1].find(name=>rest.startsWith(name)).length)
   // The world worksheets compare latitude and national data, not arbitrary layers.
   if(layer[0]!=='tw')take(/^(?:結合|和|與|搭配)(?:緯度|自然地理|自然環境)/)
   take(/^一起做(?=跨圖層)/)
   continue
  }
  if(take(/^(?:跨圖層讀圖練習|跨圖層讀圖探究|跨圖層探究|跨圖層|探究卷|探究|學習單)/)){set('inquiry','1');continue}
  const total=take(/^(?:每卷(?:共|合計)?|共|合計)(\d+|[一二兩三四五六七八九十])題/)
  if(total){set('total',num8(total[1]));continue}
  const keys=[]
  do{
   const match=topic(rest)??(keys.includes('tw_ranges')&&rest.startsWith('河川')?['河川','tw_rivers']:null)
   if(!match)throw Error('尚未辨識「'+rest.slice(0,18)+'」。請分開寫主題和題數，例如「臺灣河川兩題」。')
   keys.push(match[1]);rest=rest.slice(match[0].length)
  }while(take(/^(?:和|與|及|、)/))
  const each=take(/^各/)
  if(keys.length>1&&!each)throw Error('多個主題請寫「各幾題」，或分開寫每個主題的題數。')
  const amount=take(/^(?:每卷)?(?:考|抽|出|選)?(\d+|[一二兩三四五六七八九十])(?:題|張)/)
  if(!amount)throw Error('請在主題後寫每卷題數，例如「盆地一題」。')
  for(const k of keys){
   if(counts.has(k))throw Error('同一個主題請合併填寫，並標明每卷題數。')
   counts.set(k,num8(amount[1]))
  }
  if(take(/^,?(?:僅限|只限|限定|限|只考):?/)){
   if(keys.length!==1)throw Error('限定地名時，請分別寫出各主題、題數和地名。')
   limit(keys[0])
  }
  take(/^(?:和|與|及|加上|加|、)(?=.)/)
 }
 if(options.has('topic')||options.has('inquiry')){
  if(!options.has('topic')||counts.size||options.has('level')||options.has('total')||options.has('disjoint'))throw Error('跨圖層探究只支援一個固定主題、卷別與色彩，無法另選題數、難度、題點或重複限制。')
  options.delete('inquiry')
  return options
 }
 if(options.get('pair')==='0'&&options.has('disjoint'))throw Error('單卷沒有兩卷重複限制，請核對卷別。')
 if(!options.has('grade')||!counts.size)throw Error('請寫明年級和主題題數，例如「國一，盆地一題」。')
 options.set('topics',[...counts].map(([k,n])=>k+':'+n).join(','))
 if(!options.has('total'))options.set('total',[...counts.values()].reduce((sum,n)=>sum+n,0))
 if(pools.size)options.set('pool',[...pools].map(([k,ids])=>k+':'+ids.join('.')).join(','))
 return examParser8(options.toString(),courses,banks)
}
function supplied8(raw,courses,banks){
 let url
 try{url=new URL(raw.trim(),site8)}catch{throw Error('網址格式有誤。')}
 const path=url.origin+url.pathname
 if(![site8,inquiry8].includes(path)||url.username||url.password||url.hash||!/^(?:https:\/\/|\/GeoTeachAI\/|(?:\.\/)?(?:exam|inquiry)\.html)/i.test(raw.trim()))throw Error('請貼上 GeoTeachAI 的 exam.html 或 inquiry.html 網址。')
 if(path===inquiry8){
  const p=url.searchParams
  for(const k of [...p.keys()]){
   if(/^utm_[a-z_]+$/.test(k)){p.delete(k);continue}
   if(!['topic','pair','style'].includes(k)||p.getAll(k).length!==1)throw Error('探究網址不支援或重複指定 '+k+'。')
  }
  if(!Object.hasOwn(layers8,p.get('topic'))||!['1','0'].includes(p.get('pair')??'1')||!['bw','color'].includes(p.get('style')??'bw'))throw Error('探究主題、卷別或色彩無效。')
  return p
 }
 const p=examParser8(url.search,courses,banks)
 if(p.has('seed')&&!/^\d{1,10}$/.test(p.get('seed')))throw Error('抽題序號無效。')
 if(!p.has('grade')||!p.has('topics'))throw Error('網址未明列年級或各主題題數，無法核對。')
 return p
}
function describe8(p,banks){
 if(p.has('topic'))return {
  topic:['探究主題',layers8[p.get('topic')][0]],
  pair:['卷別',p.get('pair')==='0'?'單卷':'甲乙卷'],
  style:['印刷',p.get('style')==='color'?'彩色':'黑白']
 }
 const grade=+p.get('grade'),level=p.get('level')??(grade<7?'easy':grade>=10?'hard':'normal')
 const topics=p.get('topics').split(',').map(e=>e.split(':')).sort(([a],[b])=>a.localeCompare(b))
 const pool=new Map((p.get('pool')||'').split(',').filter(Boolean).map(e=>e.split(':')))
 const scope=topics.map(([k])=>{
  if(!pool.has(k))return banks[k].title+'全選'
  const ids=pool.get(k).split('.').sort()
  if(ids.length===Object.keys(banks[k].items).length)return banks[k].title+'全選'
  return banks[k].title+'限'+ids.map(id=>{
   const item=banks[k].items[id]
   return k==='climate'?item.source:['wind','zones','potential'].includes(k)?item.name+'（'+id+'）':item.name
  }).join('、')
 })
 return {
  grade:['年級',grade8[grade-5]],
  topics:['主題與題數',topics.map(([k,n])=>banks[k].title+' '+n+' 題').join('、')],
  total:['每卷合計',topics.reduce((a,[,n])=>a+Number(n),0)+' 題'],
  pair:['卷別',p.get('pair')==='0'?'單卷':'甲乙卷'],
  style:['印刷',p.get('style')==='color'?'彩色':'黑白'],
  level:['難度',{easy:'入門',normal:'標準',hard:'挑戰'}[level]],
  pool:['限定範圍',scope.join('、')],
  disjoint:['題點重複',p.get('pair')==='0'?'單卷不適用':p.get('disjoint')==='1'?'禁止兩卷共用題點':'盡量不重複，題點不足時可重複']
 }
}
function compare8(request,answer,courses,banks){
 const p=request8(request,courses,banks)
 const own=describe8(p,banks)
 let remote,warning=''
 if(answer.trim()){
  try{
   const supplied=supplied8(answer,courses,banks)
   if(supplied.has('topic')!==p.has('topic'))throw Error('跨圖層探究與跨主題組卷是不同卷種，請確認網址。')
   remote=describe8(supplied,banks)
  }
  catch(e){
   const extra=!p.has('disjoint')&&/兩卷不重複需要/.test(e.message)?'AI 額外指定了兩卷不得重複，與原需求不同。':''
   warning='AI 網址未通過檢查。'+extra+e.message
  }
 }
 const rows=Object.entries(own).map(([k,[label,value]])=>{
  const unspecified=!p.has(k)&&['level','style','pair','disjoint'].includes(k)&&value!=='單卷不適用'
  const actual=remote?.[k][1]
  return {label,value,actual,unspecified,diff:!!remote&&value!==actual}
 })
 // Generated links are independent of any pasted address.
 if(p.has('topic')){
  const out=new URL(inquiry8)
  out.search=new URLSearchParams({topic:p.get('topic'),pair:p.get('pair')??'1',style:p.get('style')??'bw'})
  return {rows,url:out.href,warning,notice:'跨圖層探究為固定教材，網址沒有年級參數，無法保證符合指定年級。'+(p.get('topic')==='tw'?'臺灣卷另含地震資料。':'世界卷比較城市緯度與國家統計，不能只靠緯度解釋差異。')}
 }
 const out=new URL(site8)
 for(const [k,v] of Object.entries({pair:'1',style:'bw',level:+p.get('grade')<7?'easy':+p.get('grade')>=10?'hard':'normal'}))if(!p.has(k))p.set(k,v)
 out.search=p
 return {rows,url:out.href,warning}
}
if(typeof module!=='undefined')module.exports={request8,supplied8,compare8}
else{
 const get=id=>document.getElementById(id)
 const clear=()=>{get('result').hidden=true;get('open').removeAttribute('href');get('manual').hidden=true;get('copy').textContent='複製網址'}
 get('checker').oninput=clear
 get('example').onclick=()=>{clear();get('need').value=get('need').placeholder;get('need').focus()}
 get('copy').onclick=async()=>{
  const url=get('open').href
  try{await navigator.clipboard.writeText(url);get('copy').textContent='已複製'}
  catch{get('manual').value=url;get('manual').hidden=false;get('manual').select()}
 }
 async function load8(){
  const [courses,base,practice]=await Promise.all(['courses','banks','practice'].map(async name=>{
   const r=await fetch('workshop/'+name+'.json?v=8',{cache:'no-cache'})
   if(!r.ok)throw Error('讀取題庫失敗')
   return r.json()
  }))
  const banks={...base,...practice}
  get('notice').textContent='只核對本站題庫和組卷設定，不會上傳你輸入的文字。'
  get('submit').disabled=false
  get('checker').onsubmit=e=>{
   e.preventDefault();clear()
   const answer=get('answer').value.trim()
   get('rows').replaceChildren();get('issues').replaceChildren()
   get('copy').hidden=get('open').hidden=true
   function line(parent,tag,value){const el=document.createElement(tag);el.textContent=value;parent.append(el);return el}
   try{
    const {rows,warning,url,notice}=compare8(get('need').value,answer,courses,banks)
    const diffs=rows.filter(r=>r.diff).length
    get('summary').textContent=warning?'無法核對 AI 網址':!answer?'請確認組卷設定':diffs?diffs+' 項設定不同':notice?'主題、卷別及印刷相符，年級待確認':'網址與下列設定相符'
    if(notice)line(get('issues'),'li',notice)
    if(warning)line(get('issues'),'li',warning)
    for(const {label,value,actual,unspecified,diff} of rows){
     const row=line(get('rows'),'div','')
     line(row,'strong',label)
     const desc=line(row,'div',value+(unspecified?'（未指定，採預設）':''))
     if(diff)line(desc,'span','AI 網址設定為'+actual).className='warn'
    }
    get('hint').textContent=notice?'下方網址依文字需求產生，請預覽固定題組。':'下方網址依你的文字重新產生，不沿用 AI 的抽題序號。請預覽並確認實際題目與答案。'
    get('open').href=url;get('copy').hidden=get('open').hidden=false
   }catch(err){
    get('summary').textContent='請先確認需求'
    line(get('issues'),'li',err.message)
    get('hint').textContent='尚未產生網址。可參考上方範例，或在組卷頁直接勾選。'
   }
   get('result').hidden=false;get('result').focus()
  }
 }
 load8().catch(()=>{get('notice').textContent='無法載入題庫，請重新整理後再試。'})
}
