'use strict'
const by=id=>document.getElementById(id)
const topic=by('topic'),year=by('year'),km=by('km'),go=by('go'),save=by('save'),map=by('map')
let runtime,data,current,requestId=0
function notice(text,error=false){
  by('notice').textContent=text
  by('notice').classList.toggle('error',error)
}
function years(){
  const quake=topic.value==='quakes'
  year.replaceChildren(new Option(quake?'2020–2024':'1900–2024','all'))
  if(quake)for(let y=2024;y>=2020;y--)year.add(new Option(y,y))
  year.disabled=!quake
}
function sync(){
  requestId++
  if(!save.hidden)URL.revokeObjectURL(save.href)
  save.hidden=map.hidden=by('stats').hidden=go.disabled=true
  map.removeAttribute('src')
  const t=topic.value,y=year.value,k=Number(km.value)
  history.replaceState(null,'','?'+new URLSearchParams({topic:t,year:y,km:k}))
  by('limit').textContent=t==='quakes'?'USGS 地震目錄採用世界協調時間（UTC）。距離從地表震央計算，不含震源深度。':'NOAA 收錄的重大噴發事件。同一座火山可重複噴發，事件數不等於火山座數。'
  if(!data)return
  current=data.summary.find(r=>r.topic===t&&r.year===y&&r.km===k)
  if(!current)return notice('這組條件沒有統計結果，請改選年份或距離。',true)
  by('rate').textContent=current.percent+'%'
  by('count').textContent='共 '+current.total+' 起，其中 '+current.near+' 起在 '+k+' 公里內。'
  by('stats').hidden=go.disabled=false
  notice('首次畫圖需要連網，載入時間較長。')
}
async function read(file){
  const response=await fetch(file,{signal:AbortSignal.timeout(60000)})
  if(!response.ok)throw Error(file)
  return response.text()
}
async function start(){
  const src='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
  if(!window.loadPyodide)await new Promise((resolve,reject)=>{
    const script=document.createElement('script')
    script.src=src+'pyodide.js'
    script.onload=resolve
    script.onerror=reject
    document.head.append(script)
  })
  const py=await window.loadPyodide({indexURL:src})
  await Promise.all(['lab.py','plates.geojson','coasts.geojson'].map(async name=>py.FS.writeFile(name,await read(name))))
  py.FS.writeFile('results.json',JSON.stringify(data))
  py.runPython('from lab import render')
  return py
}
go.onclick=async()=>{
  const id=++requestId,r=current
  go.disabled=true
  notice('正在載入 Python、核算事件並製圖…')
  try{
    const py=await(runtime??=start())
    if(id!==requestId)return
    py.globals.set('topic',r.topic)
    py.globals.set('year',r.year)
    py.globals.set('km',r.km)
    const result=JSON.parse(py.runPython('render(topic,year,km)'))
    if(['near','total','percent'].some(key=>result[key]!==r[key])){
      notice('重算結果與原統計不符，已停止下載。請重新整理或回報問題。',true)
      return
    }
    if(!result.svg.startsWith('<svg'))throw Error('SVG')
    const url=URL.createObjectURL(new Blob([result.svg],{type:'image/svg+xml;charset=utf-8'}))
    map.alt=topic.selectedOptions[0].text+'與板塊邊界，'+r.km+' 公里內占 '+r.percent+'%'
    map.src=save.href=url
    save.download='GeoTeachAI-'+r.topic+'-'+r.year+'-'+r.km+'km.svg'
    window.attachPrint?.(save,py,result.svg)
    save.hidden=map.hidden=false
    notice('Python 已完成製圖，筆數及比例與預先統計一致。')
    map.scrollIntoView({block:'nearest'})
  }catch(err){
    if(id===requestId){
      runtime=null
      notice('這次無法完成製圖。請確認網路再試，或展開「處理過程」查看統計。',true)
      console.error(err)
    }
  }finally{if(id===requestId)go.disabled=false}
}
by('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(location.href);notice('已複製連結，可貼給同事或 AI。')}
  catch{notice('請直接複製瀏覽器網址列中的完整連結。')}
}
topic.onchange=()=>{years();sync()}
year.onchange=km.onchange=sync
for(const opt of km.options){opt.value=opt.text;opt.text+=' 公里'}
const params=new URLSearchParams(location.search)
function choose(select){
  const v=params.get(select.id)
  if(v===null)return true
  if(!Array.from(select.options).some(o=>o.value===v))return false
  select.value=v
  return true
}
const validTopic=choose(topic)
years()
const valid=choose(year)&&choose(km)&&validTopic
sync()
read('results.json').then(text=>{
  data=JSON.parse(text)
  sync()
  if(!valid)notice('原連結有不支援的條件，已改用預設值。請確認上方選項。',true)
}).catch(()=>notice('無法取得預先統計，請重新整理。',true))
