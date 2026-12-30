const assert=require('node:assert/strict')
const {compare8}=require('./check8.js')
const courses=require('./courses.json')
const banks={...require('./practice.json'),...require('./banks.json')}
const check=(need,url='')=>compare8(need,url,courses,banks)
const example='國一，盆地一題，限臺北盆地、埔里盆地，黑白甲乙卷，題點不重複'
const href=check(example).url
const read=msg=>new URL(check(msg).url).searchParams
assert.equal(read(example).get('pool'),'basin:taipei.puli')
assert.equal(read(example).get('disjoint'),'1')
assert.equal(read('國二，臺灣山脈和臺灣河川各兩題，黑白甲乙卷，題點不重複。').get('total'),'4')
assert.equal(read('高一，氣候圖一題限東京，彩色單卷。').get('pool'),'monthly:m001')
assert.equal(read('八年級，盆地一題限臺北盆地、埔里盆地，平原一題，黑白甲乙卷').get('topics'),'basin:1,plain:1')
for(const [k,b] of Object.entries(banks)){
 const grade=courses.find(c=>c.topics.includes(k)).grades[0]
 const msg=grade+'年級，'+b.title+'１題，單卷'
 assert.equal(read(msg).get('topics'),k+':1')
 assert(!check(msg,check(msg).url).rows.some(r=>r.diff))
}
for(const msg of ['國一，盆地一題，平原一題，彩色黑白甲乙卷','國一，盆地一題限新北盆地','國一，盆地一題，不要甲乙卷','國一，盆地二題，題點不重複','國一，盆地一題，單卷甲乙卷','高一，氣候圖一題限東京，甲乙卷題點不重複','國一，平原一題，五年級','小五，板塊一題','地形區兩題','高三，地形區','高三，地形區七題','國二，地形區一題，每卷共二題','高一，盆地和山脈兩題','國一，風系一題限盛行西風','國一，盆地一題限台北盆地、臺北盆地'])assert.throws(()=>check(msg),undefined,msg)
for(const u of ['javascript:alert(1)','https://hch-stack.github.io.evil.com/GeoTeachAI/exam.html?grade=7&topics=basin:1','blank.html?grade=7&topics=basin:1','exam.html?grade=7','exam.html?topics=basin:1',href+'&pair=0',href+'#topics=plain:1',href+'&extra=1'])assert(check(example,u).warning,u)
const same=check(example,'exam.html?grade=7&topics=盆地:1&only=埔里盆地,臺北盆地&pair=1&disjoint=1')
assert(!same.warning&&!same.rows.some(r=>r.diff))
const diff=check(example,'exam.html?grade=9&topics=plain:2&pair=0&style=color&level=hard')
assert.equal(diff.rows.filter(r=>r.diff).length,8)
assert.equal(diff.url,href)
assert.equal(check('國一，盆地一題',href).rows.filter(r=>r.unspecified).length,4)
assert.throws(()=>check('國中五年級，盆地一題'))
assert.equal(read('國一，臺灣山脈和河川各兩題').get('total'),'4')
assert(check(example,href+'&seed=oops').warning)
// Regression cases from independent teacher questions.
const sixth='小六，臺灣河川三題與平原一題，彩色單卷'
assert.equal(read(sixth).get('grade'),'6')
assert.deepEqual(check(sixth,'exam.html?grade=5&topics=tw_rivers:3,plain:1&style=color&pair=0').rows.filter(r=>r.diff).map(r=>r.label),['年級'])
const second='國一，盆地兩題加海岸地標一題，標準'
assert(!read(second).has('disjoint'))
assert.match(check(second,'exam.html?grade=7&topics=basin:2,shore:1&level=normal&pair=1&disjoint=1').warning,/需要 4 個題點/)
const subjects={tw:'臺灣地形、河川、人口密度與地震',agriculture:'世界可耕地占比',industry:'世界製造業占 GDP',trade:'世界貿易占 GDP',transport:'世界港口貨櫃量',population:'世界都市人口年成長率'}
for(const [id,subject] of Object.entries(subjects)){
 const a=check('高三，'+subject+'，黑白甲乙卷','inquiry.html?topic='+id+'&utm_source=chatgpt.com')
 assert(!a.warning&&a.notice.includes('無法保證')&&!a.rows.some(r=>r.diff))
 assert(!a.url.includes('grade='))
 assert.equal(new URL(a.url).searchParams.get('topic'),id)
}
const cargo='高一，世界港口貨櫃量，彩色單卷'
assert.equal(check(cargo,'inquiry.html?topic=tw').rows.filter(r=>r.diff).length,3)
for(const url of ['inquiry.html?topic=unknown','inquiry.html?topic=tw&grade=6','inquiry.html?topic=transport&pair=1&pair=0','inquiry.html?topic=trade&style=bad','inquiry.html?topic=transport&fbclid=abc',href])assert(check(cargo,url).warning)
for(const msg of [cargo+'，每卷3題',cargo+'，挑戰',cargo+'，限東京',cargo+'，世界貿易占 GDP'])assert.throws(()=>check(msg))
const requests={
 tw:'小六，想用臺灣地形河川和人口密度一起做跨圖層讀圖練習',
 agriculture:'國三，想用世界可耕地占比和緯度的跨圖層讀圖練習',
 industry:'高一，想要製造業占 GDP 與自然地理的跨圖層讀圖練習',
 population:'小五，想用世界都市人口年成長率與自然環境的跨圖層讀圖練習',
 transport:'國二，想做世界港口貨櫃量結合緯度的跨圖層讀圖練習',
 trade:'高三，想做貿易占 GDP 結合自然地理的跨圖層讀圖練習'
}
for(const [k,msg] of Object.entries(requests)){
 const a=check(msg,'inquiry.html?topic='+k)
 assert.equal(new URL(a.url).searchParams.get('topic'),k)
 assert(!a.warning&&!a.rows.some(r=>r.diff)&&a.notice.includes('無法保證'))
 assert.throws(()=>check(msg+'，只考某一國'))
}
assert.throws(()=>check(requests.agriculture.replace('緯度','地價')))
assert.throws(()=>check(requests.industry.replace('自然地理','自然地理與宗教')))
assert.throws(()=>check(requests.tw.replace('一起做','結合緯度')))
const streams=read('小五，臺灣河川一題限花蓮溪、秀姑巒溪，兩卷不能重複')
assert.equal(streams.get('pool'),'tw_rivers:hualien.xiuguluan')
assert.equal(streams.get('disjoint'),'1')
const profile=read('高三，等高線剖面一題、地形區三題，入門')
assert.equal(profile.get('topics'),'profile:1,landforms:3')
assert.equal(profile.get('level'),'easy')
assert.equal(profile.get('grade'),'12')
assert.equal(read('小六，平原一題限嘉南平原、蘭陽平原，甲乙不重複').get('disjoint'),'1')
assert.equal(read('高二，典型植被兩題加一張氣候圖，挑戰單卷').get('total'),'3')
assert.equal(read('高一，指定氣候圖兩張限基隆和恆春，單卷').get('pool').split('.').length,2)
assert.equal(read('國二，世界湖泊兩題與運河兩題，單卷').get('total'),'4')
for(const bad of ['小六，臺灣五大山脈每卷三題，兩卷完全不能重複','國二，運河每卷兩題、甲乙卷題點完全不同','高二，兩卷每卷只考黑潮一題，兩卷題點不能重複'])assert.throws(()=>read(bad),/兩卷不重複需要/)
