const el = id => document.getElementById(id)
const mapped = el('mapped')
const stage = el('stage'), theme = el('theme'), keyword = el('keyword'), downloadable = el('downloadable')
const normalize = s => s.normalize('NFKC').replaceAll('台','臺').toLowerCase().replace(/[\s-]/g,'')
const lessons = Array.from(document.querySelectorAll('.lesson'),node=>({
  node, text:normalize(Array.from(node.querySelectorAll('.map-exercises a'),a=>a.textContent).join(' ')+' '+node.querySelector('summary').textContent+' '+node.querySelector('.task').textContent+' '+(node.querySelector('.practice')?.textContent||'')+' '+(node.querySelector('ul')?.textContent||''))
}))
function themes(){
  const topics = new Set(lessons.filter(({node})=>!stage.value||node.dataset.stage===stage.value).map(({node})=>node.dataset.theme))
  theme.replaceChildren(new Option('全部主題',''))
  for(const name of topics)theme.add(new Option(name,name))
}
function find(update=true){
  const words=keyword.value.trim().split(/\s+/).map(normalize)
  let count=0
  for(const {node,text} of lessons){
    node.hidden=!!((stage.value&&node.dataset.stage!==stage.value)||(theme.value&&node.dataset.theme!==theme.value)||(downloadable.checked&&node.dataset.csv==='0')||(mapped.checked&&!node.querySelector('.map-exercises'))||!words.every(w=>text.includes(w)))
    if(!node.hidden) count++
  }
  el('matches').textContent=count?'符合 '+count+' 條學習內容':'沒有符合的條目。請換個詞或清除條件。'
  if(count===1)lessons.find(item=>!item.node.hidden).node.open=true
  if(update){
    const params=new URLSearchParams()
    for(const f of [stage,theme,keyword])if(f.value)params.set(f.id,f.value)
    if(mapped.checked)params.set('maps','1')
    if(downloadable.checked)params.set('csv','1')
    history.replaceState(null,'',location.pathname+(params.size?'?'+params:''))
  }
}
const params=new URLSearchParams(location.search)
stage.value=params.get('stage')||''
themes()
theme.value=params.get('theme')||''
keyword.value=params.get('keyword')||''
mapped.checked=params.get('maps')==='1'
downloadable.checked=params.get('csv')==='1'
stage.onchange=()=>{themes();find()}
mapped.onchange=theme.onchange=keyword.oninput=downloadable.onchange=()=>find()
el('reset').onclick=()=>{
  stage.value=keyword.value='';mapped.checked=downloadable.checked=false
  for(const {node} of lessons)node.open=false
  themes();find()
}
find(false)
const target=el(decodeURIComponent(location.hash.slice(1)))
if(target?.classList.contains('lesson')){target.open=true;target.scrollIntoView()}

// Distinguish the suggested exercise from a teacher's own question.
for (const {node} of lessons) {
  const copy = node.querySelector('button[data-copy]')
  if(copy) copy.textContent = '複製這個練習給 AI'
  for (const item of node.querySelectorAll('li')) {
    const card = item.querySelector('a[href^="data/"]')
    const id = card?.getAttribute('href').match(/^data\/([A-Za-z0-9_-]+)\.html$/)?.[1]
    if (!id || !item.querySelector('a[href="samples/'+id+'.csv"]')) continue
    const link = document.createElement('a')
    link.href='handoff.html?table='+id
    link.textContent='用這份資料提問與製圖'
    link.className='lesson-start'
    item.append('　',link)
  }
}

// Only reviewed links. Keep the text curriculum usable without this optional file.
fetch('workshop/recommendations.json').then(r=>r.json()).then(rows=>{
 for(const [code,{grade,course,topics}] of Object.entries(rows)){
  const lesson=document.getElementById(code)
  if(!lesson||code==='地Aa-Ⅳ-1')continue
  const a=document.createElement('a')
  a.href='exam.html?'+new URLSearchParams({grade,course,topics,pair:1})
  a.textContent='建議配題 · 請核對已教範圍'
  lesson.querySelector('summary').after(a)
 }
}).catch(()=>{})
