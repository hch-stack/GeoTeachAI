const el = id => document.getElementById(id)
const stage = el('stage'), theme = el('theme'), keyword = el('keyword'), downloadable = el('downloadable')
const normalize = s => s.normalize('NFKC').replaceAll('台','臺').toLowerCase().replace(/[\s-]/g,'')
const lessons = Array.from(document.querySelectorAll('.lesson'),node=>({
  node, text:normalize(node.querySelector('summary').textContent+' '+node.querySelector('.task').textContent+' '+(node.querySelector('.practice')?.textContent||'')+' '+(node.querySelector('ul')?.textContent||''))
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
    node.hidden=!!((stage.value&&node.dataset.stage!==stage.value)||(theme.value&&node.dataset.theme!==theme.value)||(downloadable.checked&&node.dataset.csv==='0')||!words.every(w=>text.includes(w)))
    if(!node.hidden) count++
  }
  el('matches').textContent=count?'符合 '+count+' 條學習內容':'沒有符合的條目。請換個詞或清除條件。'
  if(count===1)lessons.find(item=>!item.node.hidden).node.open=true
  if(update){
    const params=new URLSearchParams()
    for(const f of [stage,theme,keyword])if(f.value)params.set(f.id,f.value)
    if(downloadable.checked)params.set('csv','1')
    history.replaceState(null,'',location.pathname+(params.size?'?'+params:''))
  }
}
const params=new URLSearchParams(location.search)
stage.value=params.get('stage')||''
themes()
theme.value=params.get('theme')||''
keyword.value=params.get('keyword')||''
downloadable.checked=params.get('csv')==='1'
stage.onchange=()=>{themes();find()}
theme.onchange=keyword.oninput=downloadable.onchange=()=>find()
el('reset').onclick=()=>{
  stage.value=keyword.value='';downloadable.checked=false
  for(const {node} of lessons)node.open=false
  themes();find()
}
find(false)
const target=el(decodeURIComponent(location.hash.slice(1)))
if(target?.classList.contains('lesson')){target.open=true;target.scrollIntoView()}
