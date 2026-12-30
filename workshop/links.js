'use strict'
// Only repair unambiguous spelling and syntax. Never drop an unknown restriction.
function examArgs(search,courses,banks){
 const args=new URLSearchParams(search.replaceAll('&amp;','&'))
 for(const k of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term','fbclid','gclid'])args.delete(k)
 for(const k of [...args.keys()]){
  if(!'grade course level style pair seed topics pool balance'.split(' ').includes(k)||args.getAll(k).length!==1)
   throw Error('網址有重複或不支援的設定，請核對 '+k)
  args.set(k,args.get(k).trim().replaceAll('台','臺'))
 }
 const grades=['小五','小六','國一','國二','國三','高一','高二','高三']
 const grade=args.get('grade')??'7'
 if(grades.includes(grade))args.set('grade',grades.indexOf(grade)+5)
 const aliases={山脈:'tw_ranges',臺灣山脈:'tw_ranges',臺灣河川:'tw_rivers',世界地形:'landforms',地形區:'landforms',板塊:'plates',洋流:'currents',風系:'wind',氣候圖:'monthly',剖面:'profile',氣候帶:'zones',典型植被:'potential'}
 const topics=new Map()
 for(const key of ['topics','pool']){
  if(!args.has(key))continue
  const seen=new Set()
  const entries=args.get(key).split(/[,，]/).map(entry=>{
   const [label,value,...extra]=entry.split(/[:：]/).map(s=>s.trim())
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
    const matches=Object.keys(items).filter(i=>items[i].name===name||(k==='climate'&&items[i].source===name))
    if(matches.length!==1)throw Error(title+'無法唯一辨識「'+name+'」，請改用題點代碼。')
    return matches[0]
   }):[]
   if(new Set(ids).size!==ids.length||ids.length<topics.get(k))throw Error(title+'題點重複或不足，請檢查勾選範圍和題數。')
   return k+':'+ids.join('.')
  })
  args.set(key,entries.join(','))
 }
 if(args.has('pool')&&!topics.size)throw Error('限定題庫時請一併指定 topics 與題數。')
 const c=courses.find(c=>c.grades.includes(+(args.get('grade')??7))&&(!args.has('course')||args.get('course')===c.id)&&[...topics.keys()].every(k=>c.topics.includes(k)))
 if(!c)throw Error('這個年級和課程無法合併指定主題，請查看組卷速查。')
 if(!args.has('balance'))args.set('balance',args.has('course')?'0':'1')
 if(!['0','1'].includes(args.get('balance')))throw Error('請確認甲乙卷配題設定。')
 args.set('course',c.id)
 return args
}
if(typeof module!=='undefined')module.exports=examArgs
