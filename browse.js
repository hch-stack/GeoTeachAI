const get=id=>document.getElementById(id)
document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{
 const target=get(button.dataset.copy)
 try{await navigator.clipboard.writeText(target.textContent);button.textContent=button.id==='copyDraft'?'已複製，請貼到 Google 表單':'已複製，請貼到 AI 對話'}
 catch{const d=target.closest('details');if(d)d.open=true;target.hidden=false;window.getSelection().selectAllChildren(target);button.textContent='請手動複製反白內容'}
})
if(get('search')){
 const q=get('search'),topic=get('topic'),kind=get('kind')
 q.value=new URLSearchParams(location.search).get('q')||''
 const norm=x=>x.toLowerCase().replaceAll('台','臺')
 const items=[...document.querySelectorAll('[data-topic]')].map(el=>[el,norm(el.textContent+" "+el.dataset.keywords)])
 function filter(){let n=0
 for(const [el,label] of items){
 const ok=(!topic.value||topic.value===el.dataset.topic)&&(!kind.value||kind.value===el.dataset.kind||kind.value==='chart'&&el.dataset.kind!=='source')&&norm(q.value.trim()).split(/\s+/).every(x=>label.includes(x))
 el.hidden=!ok;if(ok)n++}
 get('count').textContent=n?'符合 '+n+' 張':'找不到符合資料，請縮短關鍵字或改選全部主題。'}
 kind.value=new URLSearchParams(location.search).get('kind')||''
 q.oninput=topic.onchange=kind.onchange=filter;filter()
}
