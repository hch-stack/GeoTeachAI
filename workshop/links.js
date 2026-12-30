'use strict'
// Only repair unambiguous spelling and syntax. Never drop an unknown restriction.
function examArgs(search,courses,banks){
 const args=new URLSearchParams(search.replaceAll('&amp;','&'))
 for(const k of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term','fbclid','gclid'])args.delete(k)
 for(const k of [...args.keys()]){
  if(!'grade course level style pair seed topics pool only balance disjoint total'.split(' ').includes(k)||args.getAll(k).length!==1)
   throw Error('網址有重複或不支援的設定，請核對 '+k)
  args.set(k,args.get(k).trim())
 }
 const grades=['小五','小六','國一','國二','國三','高一','高二','高三']
 const grade=args.get('grade')??'7'
 if(grades.includes(grade))args.set('grade',grades.indexOf(grade)+5)
 if(!/^(?:[5-9]|1[0-2])$/.test(args.get('grade')??'7'))throw Error('請選擇小五至高三（5 至 12 年級）。')
 for(const [key,values] of Object.entries({pair:['0','1'],disjoint:['0','1'],level:['easy','normal','hard'],style:['bw','color']})){
  if(args.has(key)&&!values.includes(args.get(key)))throw Error('請核對 '+key+'，可用 '+values.join('、')+'。')
 }
 if(args.get('disjoint')==='1'&&args.get('pair')==='0')throw Error('單卷不能指定甲乙卷題點不重複。')
 const aliases={山脈:'tw_ranges',臺灣山脈:'tw_ranges',臺灣河川:'tw_rivers',世界地形:'landforms',地形區:'landforms',板塊:'plates',洋流:'currents',風系:'wind',氣候圖:'monthly',剖面:'profile',氣候帶:'zones',典型植被:'potential'}
 const topics=new Map(),sizes=new Map()
 const normalize=s=>s.normalize('NFC').replaceAll('台','臺')
 const named=(k,name)=>Object.keys(banks[k].items).filter(id=>{
  const d=banks[k].items[id]
  return normalize(d.name)===normalize(name)||(k==='climate'&&normalize(d.source)===normalize(name))
 })
 // Resolve only full names, exclusively within the explicitly selected topics.
 // Convert to pool before running the same quota and disjoint checks as old links.
 function resolveOnly(){
  if(args.has('pool'))throw Error('only 與 pool 請擇一使用，不可混用兩份限定範圍。')
  if(!topics.size)throw Error('請用 topics 指定每個主題及每卷題數。')
  const grouped=new Map([...topics.keys()].map(k=>[k,[]]))
  for(const raw of args.get('only').split(/[,，、]/)){
   const name=raw.trim()
   if(!name)throw Error('限定範圍含空白題點，請檢查地名與分隔符號。')
   const matches=[...topics.keys()].flatMap(k=>named(k,name).map(id=>[k,id]))
   if(!matches.length)throw Error('指定主題找不到「'+name+'」，請核對完整題名。')
   if(matches.length>1)throw Error('「'+name+'」對應多個題點，請改用 pool 指定主題及代碼。')
   const [k,id]=matches[0]
   grouped.get(k).push(id)
  }
  for(const [k,ids] of grouped)if(!ids.length)throw Error('缺少'+banks[k].title+'的指定題點。若只限制部分主題，請改用 pool。')
  args.set('pool',[...grouped].map(([k,ids])=>k+':'+ids.join('.')).join(','))
  args.delete('only')
 }
 for(const key of ['topics','pool']){
  if(key==='pool'&&args.has('only'))resolveOnly()
  if(!args.has(key))continue
  const seen=new Set()
  const entries=args.get(key).split(/[,，]/).map(entry=>{
   const [subject,value,...extra]=entry.split(/[:：]/).map(s=>s.trim())
   const label=normalize(subject)
   const k=Object.hasOwn(aliases,label)?aliases[label]:Object.keys(banks).find(i=>i===label||banks[i].title===label)
   if(!k||seen.has(k)||extra.length||value===undefined)throw Error('請核對主題名稱與格式，主題不能重複。'+label)
   seen.add(k)
   const {title,items}=banks[k]
   if(key==='topics'){
    const max=Math.min(6,Object.keys(items).length)
    if(!/^[1-6]$/.test(value)||+value>max)throw Error(title+'每卷可出 1 至 '+max+' 題。')
    topics.set(k,+value)
    return k+':'+value
   }
   const ids=value?value.split(/[.、]/).map(v=>{
    const name=v.trim()
    if(Object.hasOwn(items,name))return name
    const matches=named(k,name)
    if(matches.length!==1)throw Error(title+'無法唯一辨識「'+name+'」，請改用題點代碼。')
    return matches[0]
   }):[]
   if(new Set(ids).size!==ids.length||ids.length<topics.get(k))throw Error(title+'題點重複或不足，請檢查勾選範圍和題數。')
   sizes.set(k,ids.length)
   return k+':'+ids.join('.')
  })
  args.set(key,entries.join(','))
 }
 if(args.has('pool')&&!topics.size)throw Error('限定題庫時請一併指定 topics 與題數。')
 if(args.has('total')&&(!topics.size||args.get('total')!==String([...topics.values()].reduce((a,n)=>a+n,0))))throw Error('每卷總題數與各主題不符，請檢查網址是否完整。')
 for(const [k,n] of topics){
  const available=sizes.get(k)??Object.keys(banks[k].items).length
  if(args.get('disjoint')==='1'&&available<2*n)throw Error(banks[k].title+'每卷 '+n+' 題，兩卷不重複需要 '+2*n+' 個題點，目前只有 '+available+' 個。')
 }
 // Saved course links can carry inactive selections for later use.
 if(!args.has('course')&&[...sizes.keys()].some(k=>!topics.has(k)))throw Error('限定題庫包含未指定題數的主題，請核對 topics 和 pool。')
 const c=courses.find(c=>c.grades.includes(+(args.get('grade')??7))&&(!args.has('course')||args.get('course')===c.id)&&[...topics.keys(),...sizes.keys()].every(k=>c.topics.includes(k)))
 if(!c)throw Error('這個年級和課程無法合併指定主題，請查看組卷速查。')
 if(!args.has('balance'))args.set('balance',args.has('course')?'0':'1')
 if(!['0','1'].includes(args.get('balance')))throw Error('請確認甲乙卷配題設定。')
 args.set('course',c.id)
 return args
}
if(typeof module!=='undefined')module.exports=examArgs
