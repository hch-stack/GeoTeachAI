const schema='地區,數值,指標,年份,單位,類型,來源,網址'
const modes=new Map([['百分比','percent'],['強度','intensity'],['總量','amount']])
function requireValid(pass,reason){
 if(!pass)throw Error('製圖 CSV｜'+reason)
}
export function inspect(rows){
 const [header,...body]=rows
 if(header.filter(x=>schema.split(',').includes(x)).length<5)return null
 requireValid(header.join(',')===schema,'請依序填入 '+schema)
 const [,,title,year,unit,kind,agency,url]=body[0],mode=modes.get(kind)
 requireValid(mode&&/^[1-9]\d{3}$/.test(year)&&title.length<=18&&unit.length<=12&&agency.length<=26,'請確認年份、類型、指標及單位長度。')
 requireValid([title,agency,unit].every(t=>t.trim()===t&&t&&!/^[=+@-]|[<>\x00-\x1f]/.test(t))&&/^https:\/\/[^\s@]+$/i.test(url)&&URL.canParse(url),'請提供安全的文字及 HTTPS 來源網址。')
 requireValid(mode==='percent'?unit==='%':!/[％%]/.test(unit),'百分比請選百分比類型，單位填 %。')
 const values=new Map()
 for(const row of body){
  const key=row[0].trim().toUpperCase().replaceAll('台','臺'),n=Number(row[1])
  requireValid(row.slice(2).every((v,i)=>v===body[0][i+2]),'請勿混用年份、指標、單位或來源。')
  requireValid(key&&!values.has(key),'每個地區只留一筆，缺值請略過。')
  requireValid(/^-?\d+(?:\.\d+)?$/.test(row[1])&&Number.isFinite(n)&&Math.abs(n)<=Number.MAX_SAFE_INTEGER&&(mode==='intensity'||n>=0)&&(mode!=='percent'||n<=100),'請檢查數值範圍，數字不加逗號或百分號。')
  values.set(key,row[1])
 }
 return {title,year,unit,mode,agency,url,kind,values}
}
export function match(data,ref){
 requireValid(['title','year','unit','agency','url','kind'].every(k=>data[k]===ref[k])&&data.values.size===ref.values.size&&[...data.values].every(([k,v])=>ref.values.get(k)===v),'與本站同一指標的節錄不一致，請核對筆數、原始精度及出處。')
}
export function difference(data,prior){
 const lookup=new Map(prior.map(([k,y,n])=>[k,[y,n]]))
 requireValid(lookup.size===prior.length&&lookup.size===data.values.size,'前一年資料筆數不符。')
 return [...data.values].map(([k,v])=>{
  const [y,n]=lookup.get(k)||[]
  requireValid(y===String(+data.year-1)&&n?.trim()&&Number.isFinite(+n),'缺少前一年同區數值。')
  return [k,String(+((+v)-(+n)).toFixed(2))]
 })
}
export function share(data,census){
 const totals=new Map()
 for(const [town,y,t] of census){
  requireValid(y===data.year&&Number.isSafeInteger(+t)&&+t>0&&!totals.has(town),'戶籍人口資料不完整。')
  totals.set(town,+t)
  const county=town.slice(0,3)
  totals.set(county,(totals.get(county)||0)+Number(t))
 }
 requireValid(census.length===368&&totals.size===390,'戶籍人口地區不完整。')
 return [...data.values].map(([k,v])=>{
  requireValid(totals.has(k)&&Number.isInteger(+v)&&+v>=0&&+v<=totals.get(k),'請核對地名與人口子群人數，不能超過戶籍人口。')
  return [k,String(+((+v)*100/totals.get(k)).toFixed(6))]
 })
}

// Only a matching series may be subtracted. Compare unlike measures side by side.
export function combine(a,b){
 const delta=a.title===b.title
 requireValid(delta?a.year>b.year&&a.unit===b.unit&&a.kind===b.kind&&a.agency===b.agency&&a.url===b.url:a.year===b.year,'年份或統計定義不符。')
 const pairs=[],values=[]
 for(const [key,v] of a.values){
  if(!b.values.has(key))continue
  const other=b.values.get(key)
  pairs.push([key,v,other])
  values.push([key,delta?String(+(Number(v)-Number(other)).toFixed(10)):v])
 }
 requireValid(pairs.length>=2,'缺少可配對的共同地區。')
 const excluded=[...a.values.keys(),...b.values.keys()].filter(k=>a.values.has(k)!==b.values.has(k))
 return {delta,pairs,values,excluded}
}
