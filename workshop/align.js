'use strict'
{
 let pending,revision=0
 window.showLessons=async(kind,keys,grade,pools={})=>{
  const container=document.getElementById('alignment'),version=++revision
  const link=document.createElement('a')
  link.href='curriculum.html?maps=1'
  link.textContent='依課綱找空白圖與填圖練習'
  container.replaceChildren(link)
  try{
   pending??=fetch('workshop/lessons-v6.json?v=7',{cache:'no-cache'}).then(r=>r.json())
   const lessons=await pending
   if(version!==revision)return
   for(const [code,items] of Object.entries(lessons)){
    if(grade&&!code.includes(grade<7?'Ⅲ':grade<10?'Ⅳ':'Ⅴ'))continue
    const matching=items.filter(i=>i.kind===kind&&keys.includes(i.key)&&(!i.pool?.length||pools[i.key]?.every(id=>i.pool.includes(id))))
    if(!matching.length)continue
    const block=document.createElement('p'),a=document.createElement('a')
    a.href='curriculum.html#'+encodeURIComponent(code)
    a.textContent=code+'　'+matching[0].content
    block.append(a)
    for(const item of matching)block.append(document.createElement('br'),item.title+' · '+item.note)
    container.append(block)
   }
  }catch{pending=null}
 }
}
