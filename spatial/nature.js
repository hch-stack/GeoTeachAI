'use strict'
const el=id=>document.getElementById(id)
const area=el('area'), view=el('view'), go=el('go'), save=el('save'), map=el('map')
let data,runtime,current,version=0
async function read(name){
  if(window.offline) return new TextDecoder().decode(Uint8Array.from(atob(window.offline[name]),c=>c.charCodeAt(0)))
  const r=await fetch(name)
  if(!r.ok)throw Error(name)
  return r.text()
}
function notice(msg){el('notice').textContent=msg}
function table(headers,rows){
  const div=document.createElement('div'),t=document.createElement('table')
  div.className='scroll';div.tabIndex=0
  for(const [i,row] of [headers,...rows].entries()){
    const tr=t.insertRow()
    for(const v of row){
      const cell=document.createElement(i?'td':'th')
      cell.textContent=v??'缺值';tr.append(cell)
    }
  }
  div.append(t);el('tables').append(div)
}
function update(){
  version++
  if(!save.hidden)URL.revokeObjectURL(save.href)
  save.hidden=map.hidden=true;map.removeAttribute('src')
  go.disabled=false
  const a=data.find(d=>d.key===area.value)
  const o=a.options.find(v=>String(v.id)===view.value)
  current={a,o}
  if(!window.offline)history.replaceState(null,'','?'+new URLSearchParams({area:a.key,view:o.id}))
  el('tables').replaceChildren()
  el('stats').hidden=false
  const v=o.values
  if(Array.isArray(v)){
    const wet=v.filter(r=>r[7]===Math.max(...v.map(t=>t[7])))
    el('stats').textContent='預先統計 · '+v.length+' 個樣點中，'+wet.map(r=>r[0]).join('、')+'的日均降水量最高，為 '+wet[0][7]+' 毫米。'
    table(a.heading,v)
  }else{
    el('stats').textContent='預先統計 · '+v.valid+' 個有效格中，'+v.classes.filter(c=>c[1]===v.classes[0][1]).map(c=>c[0]).join('、')+'最多，占 '+v.classes[0][2]+'%。缺值 '+v.missing+' 格。'
    if(v.point.length)table(a.heading,[v.point])
    table(['地表類別','格數','占有效格 %'],v.classes)
  }
  el('detail').href='focus-'+a.key+'.txt'
  el('warn').textContent=a.warning
  notice('首次畫圖需連網。表格可左右滑動。')
}
function choose(preferred){
  const a=data.find(d=>d.key===area.value)
  el('viewTitle').textContent=a.layers.includes('climate')?'② 選月份':'② 選土壤深度'
  view.replaceChildren(...a.options.map(o=>new Option(o.title,o.id)))
  view.disabled=a.options.length===1
  if(preferred!==null&&preferred!==undefined){
    if(!a.options.some(o=>String(o.id)===preferred))throw Error('條件')
    view.value=preferred
  }
  update()
}
async function start(){
  const src='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
  if(!window.loadPyodide)await new Promise((resolve,reject)=>{
    const s=document.createElement('script');s.src=src+'pyodide.js';s.onload=resolve;s.onerror=reject;document.head.append(s)
  })
  const py=await window.loadPyodide({indexURL:src})
  await Promise.all(['analyze.py','map_layers.py','nature.py','layers.json'].map(async f=>py.FS.writeFile(f,await read(f))))
  py.runPython('from nature import render')
  return {py,idx:JSON.parse(await read('layers.json'))}
}
go.onclick=async()=>{
  const ticket=++version,{a,o}=current
  go.disabled=true;notice('正在讀取圖層，用 Python 重新計算…')
  try{
    const {py,idx}=await(runtime??=start())
    await Promise.all(a.layers.map(async key=>{
      const f=idx[key].file
      if(!py.FS.analyzePath(f).exists)py.FS.writeFile(f,await read(f))
    }))
    if(ticket!==version)return
    py.globals.set('area',a.key);py.globals.set('option',o.id)
    const result=JSON.parse(py.runPython('render(area,option)'))
    if(JSON.stringify(result.values)!==JSON.stringify(o.values))throw Error('統計不符')
    const url=URL.createObjectURL(new Blob([result.svg],{type:'image/svg+xml;charset=utf-8'}))
    save.download='GeoTeachAI-'+a.key+'-'+o.id+'.svg'
    window.attachPrint?.(save,py,result.svg)
    map.src=save.href=url;map.alt=a.label+' '+o.title+' 疊圖'
    save.hidden=map.hidden=false
    notice('Python 核算一致，已完成製圖。')
    map.scrollIntoView({block:'nearest'})
  }catch(err){
    if(ticket===version){runtime=null;notice('無法完成核算，已停止下載。請確認連線後再試。');console.error(err)}
  }finally{if(ticket===version)go.disabled=false}
}
el('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(location.href);notice('已複製這組連結。')}catch{notice('請複製網址列的完整連結。')}
}
area.onchange=()=>choose()
view.onchange=update
read('nature.json').then(text=>{
  data=JSON.parse(text)
  for(const [name,items] of [['地形、水文與氣候',data.filter(a=>a.layers.includes('climate'))],['土壤與土地覆蓋',data.filter(a=>a.layers.includes('cover'))]]){
    const g=document.createElement('optgroup');g.label=name
    for(const a of items)g.append(new Option(a.label,a.key))
    area.append(g)
  }
  const p=new URLSearchParams(location.search)
  if(p.has('area'))area.value=p.get('area')
  if(!area.value)throw Error('地區')
  choose(p.get('view'))
}).catch(()=>notice('請檢查連結條件，重新選擇地區或重新整理。'))
