/* Prebuilt and on-demand Python maps share the same preview and export path. */
if(document.documentElement.classList.contains('atlas-view')) (async()=>{
 const el=id=>document.getElementById(id)
 const root=el('aPaper'), status=el('atlasStatus')
 const url=new URL(location.href), args=url.searchParams
 const norm=s=>s.normalize('NFKC').replaceAll('台','臺').toLowerCase().replace(/[\s-]/g,'')
 const titles={taiwan:'全臺',county:'單一縣市',town:'單一鄉鎮市區',country:'國家與地區',region:'世界與區域',terrain:'地形與等高線'}
 const stems='甲乙丙丁戊己庚辛壬癸'
 const flags={grid:'aGrid',title:'aTitle',legend:'aLegend',height:'aHeight'}
 let courses,groups,cards,anchors,current,course,source,color=false,marks=[],loadId=0
 const ready=enabled=>{for(const id of ['aSvg','aPng','aPrint','aLarge','aLink','aAI'])el(id).disabled=!enabled}
 const warn=msg=>{status.textContent=msg}
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}
 const read=async path=>{
  const r=await fetch('outlines/'+path)
  check(r.ok,'無法載入圖資，請重新整理或使用 AI 圖資索引中的原檔。')
  return r
 }
 const local=href=>new URL(href).pathname.split('/outlines/')[1]
 const choose=(node,options,id)=>{
  node.replaceChildren(...options.map(([k,t])=>new Option(t,k)))
  if(id)node.value=id
 }
 const button=(parent,title,fn,selected)=>{
  const b=document.createElement('button')
  b.textContent=title;b.onclick=fn
  if(selected!==undefined)b.setAttribute('aria-pressed',selected)
  parent.append(b)
 }
 function byCourse(on,custom=false){
  el('byCustom').setAttribute('aria-pressed',custom)
  el('composeForm').hidden=!custom
  el('byCourse').setAttribute('aria-pressed',on)
  el('byPlace').setAttribute('aria-pressed',!on&&!custom)
  el('byPlacePanel').hidden=on||custom
  el('byCoursePanel').hidden=!on
 }
 function selectors(key){
  const c=cards[key],group=c.kind
  el('atlasGroup').value=group
  el('atlasCounty').hidden=group!=='town'
  if(group==='town')el('atlasCounty').value=key.slice(5,10)
  const list=groups[group].filter(k=>group!=='town'||k.slice(5,10)===el('atlasCounty').value)
  choose(el('atlasPlace'),list.map(k=>[k,cards[k].title]),key)
 }
 function lessonChoices(key){
  const panel=el('lessonMaps')
  panel.replaceChildren()
  const c=courses[course]
  if(!c){el('lessonText').textContent='沒有符合的現成底圖。請調整學段或縮短關鍵字。';return}
  el('lessonText').textContent=course+' · '+c.content
  for(const k of c.maps)button(panel,cards[k].title,()=>openMap(k),k===key)
 }
 function selectCourse(code,initial){
  const word=norm(el('atlasQuery').value),stage=el('atlasStage').value
  const list=Object.entries(courses).filter(([k,c])=>
    (!stage||stage===c.stage)&&norm([k,c.topic,c.content,...c.maps.map(m=>cards[m].title)].join(' ')).includes(word))
  choose(el('atlasLesson'),list.map(([k,c])=>[k,k+'　'+c.content]),code)
  el('atlasLesson').hidden=!list.length
  course=el('atlasLesson').value
  lessonChoices(current?.id)
  if(!initial&&course)openMap(courses[course].maps[0])
  if(!course)render()
 }
 function locationFor(k){
  const l=new URL('blank.html',location.href)
  if(current.params)l.search=current.params
  else l.searchParams.set('base',k)
  if(!el('byCoursePanel').hidden&&courses[course]?.maps.includes(k))l.searchParams.set('course',course)
  for(const [key,id] of Object.entries(flags))if(!el(id).checked&&!el(id).parentElement.hidden)l.searchParams.set(key,'0')
  if(color)l.searchParams.set('style','color')
  for(const m of marks)l.searchParams.append(m.code?'mark':'pin',m.code?m.code+':'+m.label:[m.x,m.y,m.label].join(','))
  return l
 }
 function makeMark(label,x,y,code){
  const {width,height}=source.viewBox.baseVal
  check(label.length>0&&label.length<=8&&!/[\u0000-\u001f]/.test(label),'每個標示限一至八字。')
  check(x>0&&y>0&&x<width&&y<height,'標示位置超出圖面。')
  check(!code||!marks.some(m=>m.code===code),'同一區域只能標示一次。')
  check(marks.length<40,'最多可加 40 個標示。')
  marks.push({label,x,y,code})
 }
 function markCode(pair){
  const m=pair.match(/^([0-9]{5}|[0-9]{8}):(.+)$/)
  const pt=m&&anchors[current.id]?.[m[1]]
  check(pt,'此圖無法對應指定的行政區代碼。請核對範圍與代碼。')
  makeMark(m[2],...pt,m[1])
 }
 function paintMarks(svg){
  const placed=[]
  const {width,height}=svg.viewBox.baseVal
  function node(tag,attrs){
   const n=document.createElementNS('http://www.w3.org/2000/svg',tag)
   for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v)
   svg.append(n);return n
  }
  for(const m of marks){
   const half=m.label.length*12+6
   let x,y
   outer:for(let radius=m.code?34:0;radius<240;radius+=34){
    for(let j=0;j<12;j++){
     x=Math.min(width-half,Math.max(half,m.x+radius*Math.cos(j*Math.PI/6)))
     y=Math.min(height-18,Math.max(18,m.y+radius*Math.sin(j*Math.PI/6)))
     if(placed.every(p=>Math.abs(x-p.x)>half+p.half||Math.abs(y-p.y)>34))break outer
    }
   }
   placed.push({x,y,half})
   const ink=color?'#974211':'#111'
   if(m.code||Math.hypot(x-m.x,y-m.y)>6){
    node('line',{x1:x,y1:y,x2:m.x,y2:m.y,stroke:ink,'stroke-width':1.6})
    node('circle',{cx:m.x,cy:m.y,r:3.4,fill:ink,stroke:'white'})
   }
   node('text',{x,y:y+8,'font-weight':700,'font-size':24,'text-anchor':'middle',fill:ink,stroke:'white','stroke-width':6,'paint-order':'stroke'}).textContent=m.label
  }
 }
 function render(){
  if(!source)return
  if(!el('byCoursePanel').hidden&&!course){root.replaceChildren();ready(false);return}
  const svg=source.cloneNode(true)
  for(const [id,selector] of [['aGrid','.graticule'],['aTitle','#map-title'],['aLegend','#map-legend'],['aHeight','#heights']]){
   if(!el(id).checked)svg.querySelectorAll(selector).forEach(n=>n.remove())
  }
  if(color&&current.params){
   for(const g of svg.querySelectorAll('[data-ink]'))g.setAttribute('color',g.dataset.ink)
  }else if(color){
   for(const p of svg.querySelectorAll('path[data-code]')){p.setAttribute('fill','#d8ece1');p.setAttribute('stroke','#215947')}
   for(const p of svg.querySelectorAll('path[data-height]'))p.setAttribute('stroke',Number(p.dataset.height)>=3000?'#9a4619':Number(p.dataset.height)>=2000?'#8a6a34':'#286948')
   for(const p of svg.querySelectorAll('path:not([data-code],[data-height])')){
    const sw=p.getAttribute('stroke')
    if(sw&&sw!=='none'&&sw!=='white')p.setAttribute('stroke',sw==='#222'?'#126897':'#275944')
    if(['#888','#ccc'].includes(p.getAttribute('fill')))p.setAttribute('fill',p.getAttribute('fill')==='#888'?'#c5884e':'#ead7a6')
   }
  }
  if(!el('aTitle').checked)svg.setAttribute('aria-label','空白底圖')
  paintMarks(svg)
  root.style.setProperty('--ratio',svg.viewBox.baseVal.width/svg.viewBox.baseVal.height)
  root.replaceChildren(svg)
  el('pinList').textContent=marks.map(m=>m.label+(m.code?' ('+m.code+')':'')).join('、')
  el('pinUndo').disabled=el('pinClear').disabled=!marks.length
  const link=locationFor(current.id)
  history.replaceState(null,'',link.href)
  el('aBw').setAttribute('aria-pressed',!color)
  el('aColor').setAttribute('aria-pressed',color)
  warn('')
  ready(true)
 }
 async function openMap(k,initial=false){
  const version=++loadId
  root.replaceChildren();ready(false);source=null
  warn('載入地圖中…')
  try{
   if(typeof k==='object')current=k
   else{
    check(Object.hasOwn(cards,k),'找不到指定底圖。請選擇收錄的地區。')
    current=cards[k];selectors(k);lessonChoices(k)
   }
   el('aName').textContent=current.title
   el('aSource').textContent=current.credit
   el('aMethod').textContent=current.method|| (k==='yushan'?'以玉山定位點 120.95727°E、23.47°N 為中心，裁切半徑 10 公里。1 角秒格網，等高距 100 公尺。':'使用 Python 預先繪製。標準 GeoJSON 依經度、緯度排列。行政區標示採區內代表點，非政府所在地。')
   el('aNote').textContent=current.note
   el('aGeo').hidden=!current.geojson&&!current.geo
   if(current.geo){
    el('aGeo').href=URL.createObjectURL(new Blob([current.geo],{type:'application/geo+json'}))
    el('aGeo').download=current.title+'.geojson'
   }
   if(current.geojson)el('aGeo').href=current.geojson.split('/GeoTeachAI/')[1]
   el('aLegacy').href=current.editor||'blank.html?region='+({country:'world',town:'town_'+current.id.slice(5,10),taiwan:'tw',terrain:'tw'}[current.kind]||'sea')+'&mode=blank'
   el('aLegacy').textContent=current.editor?'編輯這張圖的範圍與圖層':'其他區域的框選與疊圖工具'
   const raw=current.raw||await (await read(local(current.svg))).text()
   if(version!==loadId)return
   const doc=new DOMParser().parseFromString(raw,'image/svg+xml')
   check(doc.documentElement.localName==='svg'&&!doc.querySelector('parsererror,script,foreignObject'),'地圖格式錯誤。')
   source=document.importNode(doc.documentElement,true)
   source.setAttribute('role','img');source.setAttribute('aria-label',current.title)
   marks=[]
   el('aGrid').parentElement.hidden=!current.grid
   el('aLegend').parentElement.hidden=!source.querySelector('#map-legend')
   el('aHeight').parentElement.hidden=!source.querySelector('#heights text')
   if(initial){
    for(const [flag,id] of Object.entries(flags)){
     check(['0','1',null].includes(args.get(flag)),'圖面設定只接受 0 或 1。')
     el(id).checked=args.get(flag)!=='0'
    }
    check(['bw','color',null].includes(args.get('style')),'樣式只接受 bw 或 color。')
    color=args.get('style')==='color'
    for(const [type,value] of args){
     if(type==='mark')markCode(value)
     if(type==='pin'){
      const [x,y,...rest]=value.split(',')
      makeMark(rest.join(','),Number(x),Number(y))
     }
    }
   }
   el('pinText').value=stems[marks.length]||''
   render()
  }catch(e){
   if(version===loadId){source=null;warn(e.message+' 請重新選圖。')}
  }
 }
 function serialize(){return new XMLSerializer().serializeToString(root.firstElementChild)}
 function search(){
  const term=norm(el('atlasSearch').value)
  const list=el('hits')
  list.replaceChildren();list.hidden=!term;el('selectors').hidden=!!term
  if(!term)return
  const found=Object.values(cards).filter(c=>norm(c.title).includes(term)||norm(c.id).includes(term))
  if(!found.length)list.textContent='沒有符合的地區，請輸入其他地名或代碼。'
  for(const c of found)button(list,c.title+' · '+titles[c.kind],()=>{
   el('atlasSearch').value='';search();openMap(c.id)
  })
 }
 try{
  ready(false)
  const data=await Promise.all(['index.json','courses.json','anchors.json'].map(async p=>(await read(p)).json()))
  ;({cards,groups}=data[0]);courses=data[1];anchors=data[2]
  groups.country.sort((a,b)=>cards[a].title.localeCompare(cards[b].title,'zh-TW'))
  choose(el('atlasGroup'),Object.entries(titles))
  choose(el('atlasCounty'),groups.county.map(k=>[k.slice(7),cards[k].title]))
  for(const b of document.querySelectorAll('[data-quick]'))b.onclick=()=>{
   el('atlasSearch').value='';search();openMap(b.dataset.quick)
  }
  el('atlasSearch').oninput=search
  el('atlasGroup').onchange=e=>openMap(groups[e.target.value][0])
  el('atlasCounty').onchange=e=>openMap(groups.town.find(k=>k.slice(5,10)===e.target.value))
  el('atlasPlace').onchange=e=>openMap(e.target.value)
  choose(el('atlasStage'),[['','所有學段'],...Array.from(new Set(Object.values(courses).map(c=>c.stage)),s=>[s,s])])
  const composer=MapComposer.controls(cards)
  const dynamic=MapComposer.fields.some(k=>args.has(k))
  el('byCustom').onclick=()=>{
   byCourse(false,true)
   composer.suggestions().catch(()=>warn('無法讀取地名清單。'))
   if(!current?.params&&!dynamic){
    ++loadId;source=null;root.replaceChildren();ready(false)
    el('aName').textContent='自訂疊圖'
    el('aNote').textContent=el('aMethod').textContent=el('aSource').textContent=el('pinList').textContent=''
    el('aGeo').hidden=true
    warn('選擇範圍和圖層，再按「用 Python 製圖」。')
   }
  }
  el('byCourse').onclick=()=>{
   if(dynamic){location.assign('blank.html?course='+encodeURIComponent('地Bb-Ⅴ-3'));return}
   byCourse(true);selectCourse(course)
  }
  el('byPlace').onclick=()=>{
   if(dynamic){location.assign('blank.html');return}
   byCourse(false);if(source)render();else openMap(current?.id||'tw-town')
  }
  el('atlasStage').onchange=el('atlasQuery').oninput=()=>selectCourse()
  el('atlasLesson').onchange=e=>selectCourse(e.target.value)
  for(const id of Object.values(flags))el(id).onchange=render
  el('aColor').onclick=()=>{color=true;render()}
  el('aBw').onclick=()=>{color=false;render()}
  root.onclick=e=>{
   if(!source||!root.firstElementChild||!el('annotate').open)return
   try{
    const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(root.firstElementChild.getScreenCTM().inverse())
    const code=e.target.dataset.code,label=el('pinText').value.trim()
    if(code&&anchors[current.id]?.[code])markCode(code+':'+label)
    else makeMark(label,Math.round(point.x),Math.round(point.y))
    el('pinText').value=stems[marks.length]||'';render()
   }catch(err){warn(err.message)}
  }
  for(const id of ['pinUndo','pinClear'])el(id).onclick=()=>{
   if(id==='pinUndo')marks.pop();else marks=[]
   el('pinText').value=stems[marks.length]||'';render()
  }
  el('aPrint').onclick=()=>window.print()
  el('aAI').onclick=async()=>{
   const request=['請依下列圖資協助我製圖。我的需求是＿＿＿。',current.title,
    '目前圖面與標示 '+location.href,
    current.params?'疊圖規則 https://hch-stack.github.io/GeoTeachAI/outlines/compose.txt\n來源 '+current.links.join('\n'):'未加標示的底圖 '+current.svg,
    current.geojson?'WGS84 經度、緯度 '+current.geojson:'',
    current.credit,current.note,el('aMethod').textContent,
    '請先核對資料與範圍。需要重繪時請使用 Python，無法執行時請提供可用的製圖連結。無法查證時請明說。',
    '取圖及標示規則 '+data[0].instructions].filter(Boolean).join('\n')
   try{await navigator.clipboard.writeText(request);warn('已複製圖資與來源。貼給 AI 後，補上你的需求。')}
   catch{const box=popup('複製圖資與來源'),t=document.createElement('textarea');t.value=request;box.append(t);t.select()}
  }
  el('aLink').onclick=async()=>{
   try{await navigator.clipboard.writeText(location.href);warn('已複製目前地圖的網址，包含自訂標示。')}
   catch{const box=popup('複製製圖網址'),t=document.createElement('textarea');t.value=location.href;box.append(t);t.select()}
  }
  el('aLarge').onclick=()=>{
   const img=new Image(),src=drawURL(serialize());img.src=src
   popup(current.title,true).append(img)
   el('modal').addEventListener('close',()=>URL.revokeObjectURL(src),{once:true})
  }
  el('aSvg').onclick=()=>save(serialize(),current.title+'.svg','image/svg+xml')
  el('aPng').onclick=async()=>{
   const name=current.title
   try{const [, ,bytes]=await raster(serialize(),'image/png');save(bytes,name+'.png','image/png')}
   catch{warn('無法產生 PNG，請改下載 SVG。')}
  }
  if(dynamic){
   el('byCustom').click()
   for(const k of args.keys()){
    check([...MapComposer.fields,'style','pin',...Object.keys(flags)].includes(k)||k.startsWith('utm_')||['fbclid','gclid'].includes(k),'無法搭配的參數：'+k)
    check(k==='pin'||args.getAll(k).length===1,'參數重複：'+k)
   }
   const parsed=await composer.parse(args)
   if(parsed.stock){
    const staticURL=new URL(location.href)
    staticURL.searchParams.delete('request')
    staticURL.searchParams.set('base',parsed.stock)
    location.replace(staticURL)
    return
   }
   composer.fill(parsed.q)
   el('aName').textContent=parsed.q.name
   warn('正在載入 Python 與空間分析工具…')
   const form=el('composeForm')
   const inputs=[...form.querySelectorAll('input,button,select')]
   inputs.forEach(item=>item.disabled=true)
   try{
    const result=await MapComposer.run(parsed,warn)
    await openMap(result,true)
   }finally{inputs.forEach(item=>item.disabled=false)}
   form.oninput=()=>{
    if(!source)return
    source=null;root.replaceChildren();ready(false)
    el('aName').textContent='設定已修改'
    el('aNote').textContent=el('aMethod').textContent=el('aSource').textContent=el('pinList').textContent=''
    el('aGeo').hidden=true
    warn('請按「用 Python 製圖」更新地圖與圖資。重新製圖會清除原有標示。')
   }
   return
  }
  course=args.get('course')
  if(course){
   check(Object.hasOwn(courses,course),'找不到這個課綱代碼。')
   byCourse(true);selectCourse(course,true)
  }
  const key=args.get('base')??courses[course]?.maps[0]??'tw-town'
  check(!course||courses[course].maps.includes(key),'底圖與課綱配對不符。')
  for(const k of args.keys())check(['base','course','mark','pin','style',...Object.keys(flags)].includes(k)||k.startsWith('utm_')||['fbclid','gclid'].includes(k),'不支援的參數：'+k)
  await openMap(key,true)
 }catch(e){warn(e.message+' 請從空白底圖重新選擇。')}
})()
