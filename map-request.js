// Chinese aliases are derived from the verified labels. Colliding aliases stay unresolved.
const compact=s=>s.normalize('NFKC').replaceAll('台','臺').replace(/\s+/g,'').replace(/[。！!]$/,'')
const lead=s=>s.replace(/^(?:請)?(?:幫我|替我|給我|我要|我想要|我想|給(?:國小|國中|高中)生看)?(?:(?:用Python|使用Python)?(?:畫出|畫|做|製作|繪製|繪出)|比較|要|用)?(?:一張)?/i,'')
const method=/(地形分層設色圖|分層設色圖|分級符號圖|比例符號圖|點子圖|等值線圖|定位圖|位置圖|範圍圖|剖面路線圖)$/
function clean(raw){
 let s=lead(compact(raw)).replace(/(?:作圖|製圖|的分布地圖|分布地圖|分布圖|分佈圖)$/,'')
 // ROC dates require an explicit era. Preserve all numeric thresholds and units.
 s=s.replace(/(?:中華)?民國([1-9]\d{1,2})年/g,(_,n)=>(1911+Number(n))+'年')
 .replace(/年末/g,'年底').replaceAll('佔','占')
 .replace(/(?:長期|多年)平均年(?:降水量|降雨量|雨量)(?:\(毫米\)|\(mm\))?/g,'長期平均年降水量')
 .replace(/(?:長期|多年)年平均(?:降水量|降雨量|雨量)/g,'長期平均年降水量')
 .replace(/(?:65歲(?:及)?以上|老年|高齡)(?:人口|者)(?:占總人口(?:的)?(?:比例|比率|百分比)?|百分比|比率|比重|占比|比例(?!符號圖)|\(%\)|%)/g,'高齡人口比例')
 .replace(/(?:65歲(?:及)?以上|老年|高齡)(?:人口|者)(?:總人數|人數|數|\(人\))/g,'高齡人口人數')
 .replace(/總人口(?:數|\(人\))/g,'總人口').replace(/高齡人口比例\(%\)/g,'高齡人口比例')
 .replace(/人口密度\(人\/平方公里\)/g,'人口密度')
 .replace(/(縣|市)各鄉鎮市(?!區)/g,'$1')
 .replace(/臺灣(?:各)?縣市臺灣22縣市底/,'臺灣縣市')
 .replace(/臺灣22(?:個)?縣市/g,'臺灣縣市')
 .replace(/(臺灣|全臺灣|全臺)各?鄉鎮市(?!區)/,'$1鄉鎮')
 .replace(/,?(?:請)?(?:用|以)(分級符號|比例符號|分層設色|點子|等值線)圖(?:呈現|表示|繪製)?$/,'$1圖')

 // Keep geography, years, numeric qualifiers and explicitly named methods.
 const front=s.match(/^(分級符號|比例符號|分層設色|點子|等值線)圖?(?:呈現|表示|畫出)/)
 if(front)s=s.slice(front[0].length)+front[1]+'圖'
 s=s.replace(/(縣|市)各(?:鄉鎮市區|行政區|區)/g,'$1').replaceAll('各縣市','縣市')
 .replace(/全臺(?:灣)?(?=各?鄉鎮|縣市)/g,'臺灣').replace(/臺灣各?鄉鎮(?:市區)?/g,'臺灣鄉鎮')
 .replace(/(洲|全球|世界)各國/g,'$1').replace('世界','全球').replace('·分位數','')
 .replace('可耕地占比','可耕地占土地面積').replace('製造業占GDP','製造業附加價值占GDP')
 .replace(/(?:商品服務)?貿易占GDP(?:比例)?/,'商品服務貿易占GDP')
 .replace('每申報戶平均總所得','綜所稅申報每戶平均總所得')
 .replace('幼年人口占比','零至十四歲人口占比').replace('人口總量','總人口')
 .replace('中日韓','中國日本韓國').replace('日韓','日本韓國')
 .replace(/地表高程與海深(?=等值線圖)/,'地形與海深').replace('地形等值線圖','地形與海深等值線圖')
 .replace('地形取樣路線','剖面路線圖').replace('資料外框','範圍圖')
 .replace(/(?:氣候樣點|樣點)?位置$/,'位置圖').replace(/(?:和(?!國)|與|、|的)/g,'')
 .replace(/到(?=.+剖面路線圖)/,'至')
 const years=s.match(/\d{4}/g)||[]
 if(years.length===1){
  const y=years[0]
  s=s.replace(/\d{4}(?:年底|年)?/,'').replace('縣市年底','縣市')
  s=y+'年'+s.replace(/^縣市/,'臺灣縣市')
 }
 return s
}
export function namesFor(index){
 const lookup=new Map()
 function add(key,slug){
  if(!key)return
  lookup.set(key,lookup.has(key)&&lookup.get(key)!==slug?null:slug)
 }
 for(const [label,slug] of Object.entries(index)){
  const labels=[label]
  if(slug.startsWith('FARM'))labels.push(label.replace(/（六類稻作）/,'').replace(/各(?:鄉鎮市區|縣市)/,'').replace(/(?:稻穀)?總產量（公斤）/,'產量').replace(/(?:實際)?種植面積（公頃）/,'種植面積').replace('收量（公斤）','產量'))
  if(/^CL\d/.test(slug))labels.push(label.replace(/^(?:東亞季風|東亞|西亞|南亞|北非|東非|西非|中亞|北歐|南美洲|北美洲)/,''))
  if(/^V\d/.test(slug))labels.push(label.replace(/^火山位置判讀(.+)位置圖$/,'$1火山位置圖'))
  for(const variant of labels){
   const s=clean(variant)
   add(s,slug)
   add(s.replace(method,''),slug)
  }
 }
 return lookup
}

const layerAlias={氣象署測站:"weather",氣象站:"weather",測站:"weather",主要河川:'河川',主要河流:'河川',主要河段:'河川',河流:'河川',選錄城市:'城市',選錄城鎮:'城鎮',參考緯線:'緯線',臺鐵站:'臺鐵車站',臺鐵站點:'臺鐵車站'}
const codes={氣象署測站:'weather',河川:'rivers',補充河段:'streams',城市:'cities',城鎮:'places',臺鐵車站:'rail',緯線:'latitude',北回歸線:'latitude'}
function layerList(words){
 const tokens=words.split(/(?:以及|[,、和與+])/).map(w=>Object.hasOwn(layerAlias,w)?layerAlias[w]:w)
 if(tokens.some(w=>!Object.hasOwn(codes,w)&&!Object.values(codes).includes(w)))return null
 const keys=tokens.map(w=>codes[w]||w)
 return new Set(keys).size===keys.length?tokens:null
}
export function chineseRequest(args,index,lookup,catalog){
 if([...args.keys()].some(k=>!['製圖','需求','圖層','範圍'].includes(k)||args.getAll(k).length!==1))return false
 if(args.has('製圖')===args.has('需求')||(args.has('範圍')&&!args.get('範圍').trim()))return false
 const raw=args.get('製圖')??args.get('需求')
 if(!raw||raw.length>300)return false
 let query=compact(raw)
 if(/不要|不能|不含|排除|不加|禁止|並非|無需|不是|不可|不想|別用|請勿|不必|不需要|略過|除外|不顯示/.test(query))return false
 if(!Object.hasOwn(index,raw)&&((query.match(/(?:中華)?民國[1-9]\d{1,2}年|\d{4}/g)||[]).length>1||/\d{5}/.test(query)))return false
 // A trailing reading purpose does not change a contour map's elevation data.
 query=query.replace(/(等值線圖),(?:想|要)?(?:比較|觀察|看)海陸高差$/,'$1')
 const find=part=>Object.hasOwn(index,part)?index[part]:lookup.get(clean(part))
 let slug=find(raw)||find(query)
 let tokens=args.has('圖層')?layerList(compact(args.get('圖層'))):[]
 if(!tokens)return false
 if(!slug&&!args.has('圖層')){
  for(const m of query.matchAll(/,?(?:並)?(?:加上|加註|疊加|套疊|疊上|搭配|配上|加|疊|配|和|與)/g)){
   const tail=layerList(query.slice(m.index+m[0].length))
   if(!tail)continue
   const hit=find(query.slice(0,m.index))
   if(!hit)continue
   if(slug)return false
   slug=hit;tokens=tail
  }
 }
 if(!slug)return false
 // Annual observations are not year-end snapshots.
 const r=catalog?.[slug]
 if(/年底|年末/.test(query)&&!/^C(?:08|41|42|49)-|^T36114-/.test(slug)&&!r?.title?.includes('年底')&&!Object.entries(index).some(([label,id])=>id===slug&&label.includes('年底')))return false
 const local=r?.geo?['county','town'].includes(r.geo):/臺灣(?:各)?(?:縣市|鄉鎮)|全臺各?鄉鎮/.test(query)
 if(r&&args.has('範圍')&&r.geo!=='town')return false
 if(tokens.includes('北回歸線')&&!local)return false
 const available=r&&(r.layers??(r.kind==='contour'?[]:local?['rivers','latitude','streams','rail','places','weather']:['rivers','latitude','cities']))
 if(available&&tokens.some(w=>{
  const k=codes[w]||w
  return !available.includes(local&&k==='cities'?'places':k)
 }))return false
 args.delete('製圖');args.delete('需求');args.delete('圖層');args.set('map',slug)
 if(tokens.length)args.set('layers',tokens.join(','))
 return true
}

const regions={世界:'world',全球:'world',東亞:'east',東南亞:'sea',南亞:'south',臺灣本島:'tw',非洲:'africa',歐洲:'europe',南美洲:'sa',北美洲:'na',澳洲與紐西蘭:'oceania'}
const plainLayers={海岸線:'coast',海岸:'coast',國界:'borders',縣市界:'borders',河川:'rivers',河流:'rivers',主要河流:'rivers',主要河川:'rivers',赤道:'equator',北回歸線:'tropic',經緯線:'grid',經緯網:'grid'}
export function blankRequest(text){
 if(typeof text!=='string'||text.length>240||text.includes('#'))return null
 let s=lead(compact(text))
 const options=[]
 const style=s.match(/,?(黑白|彩色)(?=,?(?:無圖名|不顯示圖名|無圖例)?$)/)
 if(style){options.push('style='+(style[1]==='黑白'?'bw':'color'));s=s.replace(style[0],'')}
 if(/,?(無圖名|不顯示圖名)$/.test(s)){
  s=s.replace(/,?(無圖名|不顯示圖名)$/,'');options.push('title=0','legend=0')
 }else if(/,?無圖例$/.test(s)){s=s.replace(/,?無圖例$/,'');options.push('legend=0')}
 const area=Object.keys(regions).find(key=>s.includes(key))
 if(!area)return null
 const region=regions[area]
 s=s.replace(area,'').replace(/空白(?:地圖|底圖|圖)|底圖/,'#')
 if(!s.includes('#'))return null
 const words=s.replace(/的?#/,'').replace(/^,?(?:只留|只要|只有|只保留|加上|保留|顯示)/,'')
 if(!words)return null
 const names=words.split(/(?:以及|[,、和與+])/)
 const ids=names.map(n=>Object.hasOwn(plainLayers,n)?plainLayers[n]:null)
 if(ids.includes(null)||ids.length!==new Set(ids).size||names.includes(region==='tw'?'國界':'縣市界'))return null
 const allowed=region==='tw'?['coast','borders','tropic','rivers']:['coast','borders','rivers',...(['sea','africa','sa','world'].includes(region)?['equator']:[]),'grid']
 if(ids.some(id=>!allowed.includes(id)))return null
 return ['blank.html?region='+region,'mode=blank','layers='+allowed.filter(id=>ids.includes(id)).join(','),...options].join('&')
}
