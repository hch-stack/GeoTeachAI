import json
import subprocess
import unittest
from pathlib import Path

class ChineseRequests(unittest.TestCase):
    def test_every_route(self):
        js=Path('map-request.js').read_text()+"""
import fs from 'node:fs'
import assert from 'node:assert/strict'
const names=JSON.parse(fs.readFileSync('studio/zh.json'))
const alias=namesFor(names)
for(const [label,key] of Object.entries(names)){
 const q=new URLSearchParams('製圖='+encodeURIComponent(label))
 assert.ok(chineseRequest(q,names,alias),label)
 assert.equal(q.get('map'),key)
}
assert.equal(alias.get('2024年全球都市人口年成長率'),'C100-2024-value-shade-world')
const q=new URLSearchParams('製圖=請畫2025年台中市各區高齡人口占比加上河川和臺鐵車站')
assert.ok(chineseRequest(q,names,alias))
assert.equal(q.get('map'),'C08-2025-rate-shade-臺中市')
assert.equal(q.get('layers'),'河川,臺鐵車站')
for(const raw of ['製圖=2022年亞洲實測總雨量','製圖=2025年臺中市總人口','製圖=2025年臺中市高齡人口比例&製圖=全球地形','製圖=2025年臺中市高齡人口比例加上河川&圖層=城市','製圖=2025年臺中市高齡人口比例&map=C45-1']){
 assert.equal(chineseRequest(new URLSearchParams(raw),names,alias),false,raw)
}
"""
        self.assertCountEqual(json.loads(Path('studio/zh.json').read_text()).values(),json.loads(Path('studio/maps.json').read_text()))
        subprocess.run(['node','--input-type=module'],input=js,text=True,check=True)

    def test_free_text_and_invalid_restrictions(self):
        js=Path('map-request.js').read_text()+"""
import fs from 'node:fs'
import assert from 'node:assert/strict'
const get=file=>JSON.parse(fs.readFileSync(file+'.json'))
const index=get('studio/zh'),lookup=namesFor(index),catalog=get('api/stat-all')
for(const rows of Object.values(get('studio/extra')))for(const r of rows)catalog[r.slug]=r
for(const [query,slug,layers] of [
 ['請替我用python繪製一張民國114年底臺中市各區65歲及以上人口佔總人口的百分比，套疊氣象站','C08-2025-rate-shade-臺中市','weather'],
 ['2025年高雄市各行政區老年人口數，請用點子圖呈現','C08-2025-age65-dot-高雄市',null],
 ['2025年末臺灣各鄉鎮市區人口密度（人／平方公里）','T36114-2025-density-shade-town',null],
 ['2020年臺灣各鄉鎮市區人口密度','T36109-2020-density-shade-town',null],
 ['2017年臺灣各縣市65歲以上人口百分比','C41-2017-rate-shade-county',null],
 ['民國109年底臺灣22個縣市高齡人口總人數分級符號圖','C42-2020-age65-symbol-county',null],
 ['中華民國114年全台各縣市總人口數點子圖','C08-2025-total-dot-county',null],
 ['２０２２年亞洲各國老年人口（％）分布圖','C02-2022-value-shade-asia',null],
 ['亞洲各國多年平均年降雨量（毫米），疊加河流','G-WB5104-2022-value-shade-asia','河川'],
 ['全球各國長期年平均雨量分布圖','G-WB5104-2022-value-shade-world',null],
 ['比較北美洲各國2024年都市人口年成長率並疊上主要河流','C100-2024-value-shade-north','河川'],
 ['請畫出2018年歐洲貿易占GDP比例，搭配城市和緯線','C72-2018-value-shade-europe','城市,緯線'],
 ['我想用分級符號呈現2025年全台各鄉鎮甘藷產量，加台鐵車站','FARM201T-2025-yield-symbol-town','臺鐵車站'],
 ['2025年臺灣各縣市稻米產量點子圖配河流','FARMRICEC-2025-yield-dot-county','河川'],
 ['給國小生看2024年中日韓高齡人口比例','RG01-2',null],
 ['請幫我畫2025年底高雄市各區高齡人口比例','C08-2025-rate-shade-高雄市',null],
 ['非洲長期平均年降水量加選錄城市','G-WB5104-2022-value-shade-africa','城市'],
 ['畫東非地形等值線圖','ETOPO-2022-height-contour-eastafrica',null]
]){
 for(const arg of ['需求','製圖']){
  const q=new URLSearchParams({[arg]:query})
  assert.ok(chineseRequest(q,index,lookup,catalog),query)
  assert.equal(q.get('map'),slug)
  assert.equal(q.get('layers'),layers)
 }
}
const q=new URLSearchParams('需求=2025年臺灣各鄉鎮人口密度&範圍=臺中市豐原區')
assert.ok(chineseRequest(q,index,lookup,catalog))
assert.equal(q.get('範圍'),'臺中市豐原區')
for(const word of ['氣象署測站','氣象站','測站']){
 const a=new URLSearchParams('製圖=2025年臺灣各鄉鎮人口密度加上'+word)
 assert.ok(chineseRequest(a,index,lookup,catalog))
 assert.equal(a.get('layers'),'weather')
}
for(const raw of [
 '民國114年2025年臺灣各縣市老化指數','民國112年底臺灣各縣市高齡人口占比','114年臺灣各縣市高齡人口比例',
 '2025年臺灣各縣市高齡人口數分層設色圖','2025年臺灣各縣市高齡人口百分比點子圖','2025年臺灣各縣市高齡人口總人數',
 '2025年臺灣各縣市65歲以上人口百分比超過20%','2025年臺灣各縣市60歲以上人口百分比','2025年臺灣各縣市65歲以上人口人數比例',
 '2025年臺灣鄉鎮人口密度（人／公頃）','亞洲各國年降水量','亞洲2022年平均降水量','亞洲多年平均年降水量（公分）',
 '亞洲各國2022年降雨量而非長期平均','亞洲各國長期平均年降水量不要城市','請勿畫亞洲長期平均年降水量',
 '2022年底歐洲高齡人口比例','2025年臺灣縣市年底刑案發生率','2022年亞洲單年實測降雨量','2022年非洲可耕地占比加測站','2024年2025年臺灣縣市老化指數','2025年臺灣各縣市高齡人口指數','2025年臺灣縣市老化比例','2024年臺灣縣市實測總降水量','2021年臺灣縣市老化指數','2025年臺灣各縣市老化指數及高齡人口比例','2022年亞洲長期平均年降水量','2025年臺灣縣市稻米產量',
 '2024年臺灣各鄉鎮人口密度','2025年臺中市總人口','2025年臺灣縣市總人口比例符號圖','2025年臺灣各鄉鎮人口密度，不要河川',
 '亞洲長期平均年降水量配北回歸線','2024年歐洲都市人口年成長率加城市和選錄城市','2024年歐洲都市人口年成長率加高速公路',
 '2022年亞洲可耕地占比&範圍=臺中市','日本周邊地形等值線圖加河流','2025年高雄市高齡人口比例&需求=別的','2024年歐洲都市人口年成長率&圖層=']){
 const args=new URLSearchParams('製圖='+raw), original=args.toString()
 assert.equal(chineseRequest(args,index,lookup,catalog),false,raw)
 assert.equal(args.toString(),original)
}
const regionsData=get('workshop/regions')
for(const [region,{title,layers}] of Object.entries(regionsData)){
 const names=layers.map(k=>({coast:'海岸線',borders:region==='tw'?'縣市界':'國界',equator:'赤道',tropic:'北回歸線',grid:'經緯線',rivers:'河川'})[k])
 const request='畫一張'+title+'空白地圖只保留'+names.join('、')+'，彩色'
 const out=new URL(blankRequest(request),'https://example.org')
 assert.equal(out.pathname,'/blank.html',request)
 assert.equal(out.searchParams.get('region'),region)
 assert.equal(out.searchParams.get('mode'),'blank')
 assert.equal(out.searchParams.get('style'),'color')
 assert.equal(out.searchParams.get('layers'),layers.join(','))
}
for(const q of ['只要歐洲赤道的空白底圖','臺灣本島底圖只留國界','臺灣本島底圖不要河川','世界底圖只留海岸和海岸線','只留國界的亞洲空白圖','非洲底圖只要海岸和車站','南亞底圖只要北回歸線','非洲#赤道'])assert.equal(blankRequest(q),null,q)
"""
        subprocess.run(['node','--input-type=module'],input=js,text=True,check=True)
