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
