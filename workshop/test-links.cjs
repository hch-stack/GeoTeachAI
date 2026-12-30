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
