const el = id => document.getElementById(id)
const mapped = el('mapped')
const stage = el('stage'), theme = el('theme'), keyword = el('keyword'), downloadable = el('downloadable')
const normalize = s => s.normalize('NFKC').replaceAll('台','臺').toLowerCase().replace(/[\s-]/g,'')
const lessons = Array.from(document.querySelectorAll('.lesson'),node=>({
  node, text:normalize(Array.from(node.querySelectorAll('.map-exercises a'),a=>a.textContent).join(' ')+' '+(node.querySelector('.selection')?.textContent||'')+' '+node.querySelector('summary').textContent+' '+(node.querySelector('.task')?.textContent||'')+' '+(node.querySelector('.practice')?.textContent||'')+' '+(node.querySelector('ul')?.textContent||''))
}))
function themes(){
  const topics = new Set(lessons.filter(({node})=>!stage.value||node.dataset.stage===stage.value).map(({node})=>node.dataset.theme))
  theme.replaceChildren(new Option('全部主題',''))
  for(const name of topics)theme.add(new Option(name,name))
}
// Expand a concept, but retain place, year and all other search conditions.
function matchesLesson(text,word){
  if(text.includes(word))return true
  const age=/人口老齡化|人口老化|人口高齡化|高齡化|老化/
  if(!age.test(word)||!/(高齡|老化|老齡)/.test(text))return false
  return word.split(age).every(part=>text.includes(part))
}
function find(update=true){
  const words=keyword.value.trim().split(/\s+/).map(normalize)
  let count=0
  for(const {node,text} of lessons){
    node.hidden=!!((stage.value&&node.dataset.stage!==stage.value)||(theme.value&&node.dataset.theme!==theme.value)||(downloadable.checked&&node.dataset.csv==='0')||(mapped.checked&&!node.querySelector('.map-exercises'))||!words.every(w=>matchesLesson(text,w)))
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
    const level=node.dataset.stage.startsWith('普高')?'高中':node.dataset.stage.match(/^(國小|國中|高中)/)?.[0]
    link.href='handoff.html?table='+id+(level?'&stage='+encodeURIComponent(level):'')
    link.textContent='用這份資料提問與製圖'
    link.className='lesson-start'
    item.append('　',link)
  }
}
