"""Recompute site summary facts without a map or an AI."""
import json,hashlib
from pathlib import Path
from spatial import zones
root=Path('spatial')
def read(name):return json.loads((root/name).read_bytes())
def write(name,doc):(root/name).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False))
rain=read('weather31.json')
write('rain31.json',dict(rain=dict(file='weather31.json',title='自動站月雨量',source=[rain['source']],period='2026 年 9–11 月',credit=rain['provider']+' · '+rain['license']+'，依完整日值加總。',sha256=hashlib.sha256((root/'weather31.json').read_bytes()).hexdigest())))
groups={}
for name,(w,s,e,n) in read('zones.json').items():
    if zones._record(name)[0]=='adm0':continue
    def inside(x,y):return w<=x<=e and s<=y<=n and zones.classify(name,x,y)=='inside'
    sites=[r for r in rain['sites'] if inside(r['lon'],r['lat'])]
    out={}
    for m in ['2026-09','2026-10','2026-11']:
        v=[t['total_mm'] for r in sites for t in r['months'] if t['month']==m and t['total_mm']!=None]
        out[m]=dict(n=len(v),mean_mm=round(sum(v)/len(v),2) if v else None)
    groups[name]=dict(auto=sum(inside(t['x'],t['y']) for t in read('auto.json')),rain=out)
write('areas31.json',dict(note='auto 逐時快照站點數，rain 氣象署月雨量完整站數與站點算術平均。界線上的點不計。未作面積加權，兩批測站不同，無完整站不推論無雨。',sources=['auto.json','weather31.json','zones.json','local.json'],areas=groups))
