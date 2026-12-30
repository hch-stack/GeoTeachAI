// Exact Chinese names first. Never choose between two map methods implicitly.
const clean=s=>s.replaceAll('台','臺').replace(/\s+/g,'').replace(/^請(?:幫我)?(?:畫出|畫|製作)/,'')
 .replace(/(縣|市)各(?:鄉鎮市區|行政區|區)/g,'$1').replaceAll('各縣市','縣市').replaceAll('年底','年')
 .replaceAll('高齡人口占比','高齡人口比例').replaceAll('全臺各鄉鎮','臺灣鄉鎮').replaceAll('全臺縣市','臺灣縣市')
 .replaceAll('各國','').replace('世界','全球')
 .replace(/^(.*?)([12]\d{3})年?(.*)$/,(full,pre,yr,post)=>/[12]\d{3}/.test(pre+post)?full:yr+'年'+pre+post)
export function namesFor(index){
 const lookup=new Map()
 for(const [label,slug] of Object.entries(index)){
  const s=clean(label)
  for(const candidate of [s,s.replace(/(地形分層設色圖|分層設色圖|分級符號圖|比例符號圖|點子圖|等值線圖|定位圖|位置圖|範圍圖)$/,'')]){
   if(!candidate)continue
   lookup.set(candidate,lookup.has(candidate)&&lookup.get(candidate)!==slug?null:slug)
  }
 }
 return lookup
}
export function chineseRequest(args,index,lookup){
 const query=args.get('製圖')||''
 const segments=query.split(/加上|疊上|搭配|配上/)
 if(segments.length>2||args.has('map')||args.has('layers')||args.has('focus')||args.getAll('製圖').length!==1||args.getAll('圖層').length>1||args.getAll('範圍').length>1||segments.length===2&&args.has('圖層'))return false
 const slug=Object.hasOwn(index,segments[0])?index[segments[0]]:lookup.get(clean(segments[0]))
 if(!slug)return false
 args.delete('製圖');args.set('map',slug)
 if(segments.length===2||args.has('圖層')){
  const words=segments[1]??args.get('圖層')
  args.set('layers',words.replace(/[和與＋]/g,','));args.delete('圖層')
 }
 return true
}
