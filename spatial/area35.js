'use strict'
let previousSoil=0,temporary35=[]
const make35=(b,z,join)=>'explore.html?'+new URLSearchParams({box:b.join(','),...(z?{zone:z}:{}),land:join?'join':'cover'})+'#land35'
function recommend35(text,areas,why){
 const link=(href,title)=>{const a=document.createElement('a');a.href=href;a.textContent=title;why.append('　',a)}
 const cover=/土地覆蓋|地表覆蓋|建成區|樹木|林地|耕地|草地|森林/.test(text)
 const joint=/土壤|表土|黏土|酸鹼|有機碳/.test(text)&&/坡|高程|高度|海拔|河|溪/.test(text)
 if(!cover&&!joint)return false
 if(/耕地|林地|森林/.test(text)&&/產量|單產|收量|作物產值/.test(text)){
  why.textContent='土地覆蓋無法提供農產量。請選作物、年度和統計地區。'
  link('../direct/access.txt','查農業統計表');return true
 }
 const deep=joint||/坡|高程|海拔|河川|河道|距河|土壤|黏土|表土/.test(text)
 if(/變遷|變化|趨勢|預測|未來|即時|造成|導致|原因|證明|風險|最新|(?:19\d\d|20(?!21)\d\d)年/.test(text)){
  why.textContent='只有 2021 年土地覆蓋，無法證明因果、預測或比較歷年變化。請改查單年分布或提供其他年份的資料。';return true
 }
 if(/公頃|平方公里|面積/.test(text)){
  why.textContent='這裡能比較有效格數占比。若要實際面積，需另做面積加權及完整性檢查。';return true
 }
 if(/(^|[^0-9])100(公里|km)/.test(text)&&/樣點/.test(text)&&/河/.test(text)&&!areas.length){
  why.textContent='按距世界主要河線 100 公里分組，對照 18 個可比較樣點的中位數。'
  link('points35.txt','查看記錄和分組結果');return true
 }
 if(!areas.length){
  why.textContent='請先指定完整地名或拖曳框選，再按「統計土地覆蓋」。'
  if(deep)link('points35.txt','讀取 20 個五圖層樣點')
  else link('compare.html#land','輸入兩組中心座標')
  return true
 }
 if(areas.some(a=>a.name==='全球')){why.textContent='全球範圍過大，請分區查詢。';return true}
 if(areas.length>2){why.textContent='請先選一至兩個同層級地區。';return true}
 why.textContent=deep?'建議先看 2021 土地覆蓋，再選取範圍中心附近一個有效格，對照地形、河線與表土。單點不能代表全區。':'建議依界線裁切 ESA WorldCover 2021，計算各類有效格數占比。大範圍為抽樣估計。'
 for(const {name} of areas)link(make35(places[name],name==='全球'?'':name,deep),name+'｜開啟設定')
 if(areas.length===2)why.append('　分別開啟兩地，先核對抽樣間距和缺值。')
 return true
}
async function file35(p,f){
 if(!p.FS.analyzePath(f).exists)p.FS.writeFile(f,await read(f))
}
async function join35(p,focus){
 const {lon:x,lat:y}=focus
 if(Math.abs(y)>=85||Math.abs(x)>=179.998)throw Error('中心點超出可用地形範圍')
 const channel=x>=119&&x<=123&&y>=21&&y<=26?'streams':'rivers'
 await file35(p,meta[channel].file)
 await tiles([x-.002,y-.002,x+.002,y+.002],p)
 const soil='https://rest.isric.org/soilgrids/v2.0/properties/query?lon='+x+'&lat='+y+'&property=clay&property=sand&property=phh2o&property=soc&depth=0-5cm&depth=5-15cm&depth=15-30cm&value=mean'
 p.globals.set('xy35',JSON.stringify([x,y]))
 const cover=p.runPython('compare32.cover_url(*json.loads(xy35))')
 async function get(url){
  try{const res=await fetch(url,{signal:AbortSignal.timeout(25000)});return res.ok?await res.json():null}catch{return null}
 }
 const delay=Math.max(0,13000-(Date.now()-previousSoil))
 if(delay)await new Promise(resolve=>setTimeout(resolve,delay))
 previousSoil=Date.now()
 const [sd,cd]=await Promise.all([get(soil),get(cover)])
 p.globals.set('point35',JSON.stringify([x,y,sd,soil,cd,channel]))
 return JSON.parse(p.runPython('area35.point_from_browser(*json.loads(point35))'))
}
function download35(content,type,name,title){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([content],{type}))
 temporary35.push(a.href)
 a.download=name;a.textContent=title
 $('exports35').append(a)
 return a.href
}
async function run35(){
 const b=coords.map(c=>Number(c.value)),deep=$('join35').checked
 const note=$('status35')
 $('out35').hidden=true;$('result').hidden=true
 if(coords.some(c=>!c.value||!c.checkValidity())||!b.every(Number.isFinite)||$('go').disabled){
  note.textContent='請先確認地名或四個邊界座標。';return
 }
 $('controls').inert=true;$('advise').disabled=true
 note.textContent='正在載入 Python 和界線…'
 try{
  engine??=await start()
  const p=engine
  for(const f of ['area35.py','grid34.py','analyze.py','zones.json',...(zone?['zones-data.json']:[]),...(deep?['compare32.py','surface.py']:[])])await file35(p,f)
  if(deep)p.runPython('import compare32')
  p.globals.set('params35',JSON.stringify([b,zone]))
  const urls=JSON.parse(p.runPython('import json,area35\nplan35=area35.plan(*json.loads(params35))\nblocks35={}\njson.dumps([t["url"] for t in plan35["tiles"]])'))
  for(const [i,url] of urls.entries()){
   note.textContent='正在取得 2021 年土地覆蓋 '+(i+1)+' / '+urls.length
   const res=await fetch(url,{signal:AbortSignal.timeout(50000)})
   if(!res.ok)throw Error('有圖幅無法取得，已停止，未以其他圖幅推估。')
   const buf=new Uint8Array(await res.arrayBuffer())
   if(buf.length>220000)throw Error('回傳資料過大')
   p.FS.writeFile('slice35.npy',buf)
   p.globals.set('file35url',url)
   p.runPython('blocks35[file35url]=open("slice35.npy","rb").read()')
  }
  const {svg,summary:s}=JSON.parse(p.runPython('json.dumps(area35.compute(plan35,blocks35.__getitem__))'))
  temporary35.forEach(u=>URL.revokeObjectURL(u));temporary35=[]
  $('exports35').replaceChildren()
  $('image35').src=download35(svg,'image/svg+xml','WorldCover-2021.svg','下載地圖')
  window.attachPrint?.($('exports35').lastElementChild,p,svg)
  $('counts35').textContent=s.area+'｜2021 年　'+s.method+'。有效 '+s.valid+' 格，缺值 '+s.missing+' 格。'+s.classes.map(r=>r.label+' '+r.percent+'%').join('、')+'。'+s.limits
  $('out35').hidden=false;$('point35').textContent=''
  if(deep){
   note.textContent='正在對照中心附近有效格的高程、坡度、河線、土壤及地表…'
   try{
    const r=s.point=await join35(p,s.focus),v=r.soil_0_5cm
    $('point35').textContent='單點對照（'+r.lon+'°, '+r.lat+'°）　高程 '+(r.elevation_m??'缺值')+' m，坡度 '+(r.slope_deg??'缺值')+'°，距'+(r.river_layer==='streams'?'水利署河線':'世界主要河線或湖心線')+' '+(r.river_km??'缺值')+' km，表土 0–5 cm 黏土 '+(v?.clay_pct??'缺值')+'%，pH '+(v?.ph??'缺值')+'，土地覆蓋 '+(r.cover??'缺值')+'。'+r.notes.join('')+'各層尺度不同，不能以此點推論全區或因果。'
   }catch(err){s.point=null;$('point35').textContent='單點資料不足，僅提供土地覆蓋統計。'}
  }
  download35(JSON.stringify(s,null,2),'application/json','GeoTeachAI-area.json','下載統計與來源')
  $('sources35').textContent=s.credit+' '+(s.boundary?.credit||'')+(s.point?' '+s.point.credit.join(' '):'')
  history.replaceState(null,'',make35(b,zone,deep))
  note.textContent='土地覆蓋統計完成。可複製網址分享這組設定。'
 }catch(err){note.textContent=err.user||String(err).trim().split('\n').pop()}
 finally{$('controls').inert=false;$('advise').disabled=false;$('notice').textContent=''}
}
