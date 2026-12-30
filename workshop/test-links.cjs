const assert=require('node:assert/strict'),fs=require('node:fs')
const courses=require('./courses.json'),banks={...require('./practice.json'),...require('./banks.json')}
const parse=require('./links.js')
const read=s=>parse(s,courses,banks)
for(const [url] of fs.readFileSync(__dirname+'/assign.html','utf8').matchAll(/\?grade=[^"<]+(?=")/g))read(url)
for(const [k,b] of Object.entries(banks)){
 const grade=courses.find(c=>c.topics.includes(k)).grades[0]
 for(const id of Object.keys(b.items)){
  const spec='?grade='+grade+'&topics='+k+':1&pool='+k+':'+id
  assert.equal(read(spec).get('pool'),k+':'+id)
 }
}
assert.equal(read('?grade=高一&amp;topics=氣候圖：1&pool=monthly:東京').get('pool'),'monthly:m001')
assert.equal(read('?grade=7&topics=山脈:1，臺灣河川:2').get('course'),'taiwan')
for(const s of ['tw_ranges:1&pool=tw_ranges:假的','plain:3&pool=plain:嘉南平原','tw_rivers:8','lake:1&course=island','wind:1&pool=wind:盛行西風','hill:1&topics=plain:1','hill:1&pool=hill:','hill:1&extra=1','plain:1,plain:1'])assert.throws(()=>read('?grade=7&topics='+s))
const strict='?grade=8&pair=1&disjoint=1&total=2&topics=plain:1,basin:1&pool=plain:west.east,basin:taipei.puli'
assert.equal(read(strict).get('course'),'terrain')
assert.equal(read(strict).get('disjoint'),'1')
for(const bad of [strict.replace('west.east','west'),strict.replace('pair=1','pair=0'),strict.replace('total=2','total=1'),strict.replace('grade=8','grade=4'),strict.replace('grade=8','grade=08'),strict.replace('pair=1','pair=true'),strict.replace('disjoint=1','disjoint=2'),'?grade=7&topics=plain:1&pool=basin:puli','?grade=7&total=2'])assert.throws(()=>read(bad))
assert.equal(read('?grade=8&course=taiwan&topics=plain:1&pool=basin:').get('pool'),'basin:')
for(const [k,b] of Object.entries(banks)){
 const grade=courses.find(c=>c.topics.includes(k)).grades[0]
 for(let n=1;n<=Math.min(6,Object.keys(b.items).length);n++){
  const s='?grade='+grade+'&pair=1&disjoint=1&topics='+k+':'+n+'&total='+n
  if(2*n<=Object.keys(b.items).length)assert.equal(read(s).get('topics'),k+':'+n)
  else assert.throws(()=>read(s))
 }
}

// Complete names can be mixed in any order. Sharing uses the old pool format.
const shortcut='?grade=7&topics=盆地:1,平原:1&pair=1&disjoint=1&only=台北盆地、嘉南平原，埔里盆地, 蘭陽平原'
const resolved=read(shortcut)
assert.equal(resolved.get('pool'),'basin:taipei.puli,plain:west.east')
assert(!resolved.has('only'))
assert.equal(read(resolved.toString()).toString(),resolved.toString())
assert.equal(read('?grade=10&topics=monthly:1&only=仙台').get('pool'),'monthly:m007')
assert.equal(read('?grade=10&topics=monthly:1&pool=monthly:仙台').get('pool'),'monthly:m007')
assert.equal(read('?grade=10&topics=climate:1&only=新加坡').get('pool'),'climate:CL05')
for(const query of ['only=臺北盆地','topics=basin:1&only=','topics=basin:1&only=台北盆地,臺北盆地','topics=basin:1&only=臺北盆地,','topics=basin:1&only=埔里','topics=basin:1&only=taipei','topics=basin:1&only=嘉南平原','topics=basin:1&only=臺北盆地&pool=basin:puli','topics=basin:1&only=臺北盆地&only=埔里盆地','topics=basin:1,plain:1&only=臺北盆地','topics=basin:2&only=臺北盆地','topics=basin:1&only=臺北盆地&disjoint=1','topics=wind:1&only=盛行西風'])assert.throws(()=>read('?grade=7&'+query))
const ambiguous={...banks,plain:{...banks.plain,items:{...banks.plain.items,other:{name:'臺北盆地'}}}}
assert.throws(()=>parse(shortcut,courses,ambiguous),/多個題點/)
for(const [k,b] of Object.entries(banks)){
 const grade=courses.find(c=>c.topics.includes(k)).grades[0]
 for(const [id,d] of Object.entries(b.items)){
  const name=k==='climate'?d.source:d.name
  const query='?grade='+grade+'&topics='+k+':1&only='+encodeURIComponent(name)
  const same=Object.values(b.items).filter(v=>(k==='climate'?v.source:v.name)===name)
  if(same.length===1)assert.equal(read(query).get('pool'),k+':'+id)
  else assert.throws(()=>read(query))
 }
}
// Each published curriculum link must parse without dropping its regional pool.
for(const lesson of Object.values(require('./catalog7.json').lessons)){
 for(const m of lesson.exercises.filter(x=>x.kind==='exam')){
  const url=new URL(m.url)
  for(const grade of m.grades)for(const level of m.levels){
   url.searchParams.set('grade',grade)
   url.searchParams.set('level',level)
   const args=read(url.search)
   if(m.pool.length)assert.equal(args.get('pool'),m.key+':'+m.pool.join('.'))
  }
 }
}
