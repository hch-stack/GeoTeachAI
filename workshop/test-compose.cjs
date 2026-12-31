const assert=require('node:assert/strict')
const compose=require('./compose.js')
const {cards}=require('../outlines/index.json')
const centers=require('../outlines/centers.json')
const parse=o=>compose.parse(new URLSearchParams(o),cards,centers)
for(const [sentence,center,radius,interval] of [
 ['請幫我畫一張以玉山為中心，半徑五公里的等高線圖，等高距五十公尺','玉山',5,50],
 ['玉山周邊5公里，等高距50公尺，疊加河川與氣象站','玉山',5,50],
 ['東京附近八十公里，等高距200公尺，疊加國界','東京',80,200],
 ['大霸尖山周邊3.5公里，等高距20公尺','大霸尖山',3.5,20]
]){
 const {q,params}=parse({request:sentence})
 assert.equal(q.center,center);assert.equal(q.radius,radius);assert.equal(q.interval,interval)
 assert.deepEqual(parse(params).q,q)
}
assert.equal(parse({request:'玉山附近十公里範圍的等高線'}).stock,'yushan')
assert.equal(parse({request:'台中市，鄉鎮界、河川與台鐵車站'}).q.area,'county-66000')
assert.equal(parse({area:'全臺灣',layers:'鄉鎮界'}).q.area,'tw-county')
assert.equal(parse({area:'日本',layers:'城市,國界'}).q.area,'JPN')
assert.equal(parse({area:'連江縣南竿鄉',layers:'鄉鎮界'}).q.area,'town-09007010')
assert.deepEqual(parse({center:'-73.5,40',radius:12,layers:'城市'}).q.xy,[-73.5,40])
assert.deepEqual(parse({bbox:'7,45,8,46',interval:100,layers:'等高線'}).q.bbox,[7,45,8,46])
for(const input of [
 'area=中區&layers=城市','area=日本&interval=50&layers=國界','center=玉山&radius=9&layers=等高線',
 'center=玉山&radius=5000&layers=氣象站','center=玉山&radius=0&layers=氣象站',
 'center=不存在&radius=2&layers=城市','center=玉山&radius=4&area=日本&layers=河川',
 'center=23,121&radius=4&layers=河川','bbox=170,30,-170,40&layers=河川',
 'request=玉山周邊5公里，等高距50公尺，疊加醫院','request=日本，河川&layers=國界',
 'bbox=1,2,3,&layers=國界','area=日本&layers=河川&layers=城市',
 'area=日本&layers=等高線&interval=1','area=日本&layers=等高線&interval=1e2'
])assert.throws(()=>parse(input),input)
