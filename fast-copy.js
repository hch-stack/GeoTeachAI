const byId=id=>document.getElementById(id)
const input=byId('fastQuery'), output=byId('fastText'), button=byId('fastCopy'), status=byId('fastStatus')
const norm=s=>s.trim().toLowerCase().replaceAll('台','臺')
let cache
async function load(){
 const response=await fetch('quickdata/index.json')
 if(!response.ok)throw Error()
 const urls=Object.values(await response.json()).filter(u=>u.includes('/quickdata/'))
 return Promise.all(urls.map(async url=>{
  const res=await fetch('quickdata/'+new URL(url).pathname.split('/').pop().replace(/\.html$/,'.json'))
  if(!res.ok)throw Error()
  return {...await res.json(),url}
 }))
}
function clear(){
 output.value=''
 output.hidden=button.disabled=true
 status.textContent=''
}
input.addEventListener('input',clear)
byId('fastFind').onsubmit=async e=>{
 e.preventDefault()
 clear()
 const query=input.value
 const terms=norm(query).split(/[、,，\s]+/).filter(Boolean)
 if(!terms.length)return
 status.textContent='正在讀取…'
 try{
  const pages=await (cache??=load())
  if(query!==input.value)return
  const matched=new Set()
  let count=0
  const lines=[]
  for(const page of pages){
   const rows=page.rows.filter(([name])=>{
    const keys=terms.filter(t=>norm(name).includes(t))
    keys.forEach(t=>matched.add(t))
    return keys.length
   })
   if(!rows.length)continue
   count+=rows.length
   lines.push(page.title,page.note,page.url,...Object.entries(page.links).map(pair=>pair.join(' ')),
    page.fields.join('\t'),...rows.map(r=>r.join('\t')))
  }
  const missing=terms.filter(t=>!matched.has(t))
  if(missing.length){status.textContent='查不到「'+missing.join('、')+'」，請縮短地名或改查核心資料庫。';return}
  if(lines.join('\n').length>12000){status.textContent='找到 '+count+' 筆，請縮小範圍。';return}
  status.textContent='找到 '+count+' 筆，請確認地名與測站。'
  output.value=[document.getElementById('sourcePolicy').textContent,'GeoTeachAI 選取資料，僅比較列出的地區或測站。請列原值、單位、來源和對應製圖網址，區分百分比與百分點，無法核實請說明。',...lines].join('\n')
  output.hidden=button.disabled=false
 }catch{cache=null;status.textContent='資料未完整載入，請重新查詢。'}
}
button.onclick=async()=>{
 try{await navigator.clipboard.writeText(output.value);status.textContent='已複製，貼給 AI 後再加上你的問題。'}
 catch{output.focus();output.select();status.textContent='請手動複製選取的文字。'}
}
