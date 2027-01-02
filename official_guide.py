"""Build compact, static teacher and AI views without fetching external data."""
from source_policy import POLICY
import csv
from official.flow import plan
import hashlib
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlencode

ROOT=Path('official')
BASE='https://hch-stack.github.io/GeoTeachAI/'
SCOPE={'world':'全球','county':'臺灣縣市','town':'臺灣鄉鎮市區'}

def label(r):
    return SCOPE[r['scope']]+r['title']

def name(r):
    return r['year']+'年'+label(r)

def url(r,other=None):
    params={'官方':name(r)}
    if other:params['比較']=name(other)
    return BASE+'?'+urlencode(params)+'#map'

def dump(file,obj):
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n'
    if len(data.encode())>24000:raise ValueError(file)
    (ROOT/file).write_text(data)

def register(new):
    sources=json.loads((ROOT/'sources.json').read_text())
    sources.update(new)
    scopes={}
    for k,r in sources.items():
        assert re.fullmatch('[a-z][a-z0-9]*',k)
        path=ROOT/(k+'.csv')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['csv_sha256'],k
        with path.open(encoding='utf-8-sig') as f:
            scopes[k]={row['地區'] for row in csv.DictReader(f)}
        assert len(scopes[k])==r['rows'] and r['csv']==BASE+'official/'+k+'.csv',k
    assert len(set(map(name,sources.values())))==len(sources)
    for k,r in sources.items():
        others=[a for a,b in sources.items() if a!=k and r['scope']==b['scope'] and len(scopes[k]&scopes[a])>=2]
        r['same_indicator']=[a for a in others if r['series']==sources[a]['series']]
        r['same_year']=[a for a in others if r['year']==sources[a]['year']]
    (ROOT/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')

def pins(sources):
    p=ROOT/'convert.py'
    text=p.read_text()
    before,tail=text.split('# BEGIN generated source pins\n')
    _,after=tail.split('# END generated source pins')
    fields=['download','title','year','unit','kind','agency','source']
    block='SAMPLES = {\n'+''.join(f'    {k!r}: {tuple(r[x] for x in fields)!r},\n' for k,r in sources.items())+'}\n'
    block+='EXPECTED = {\n'+''.join(f"    {k!r}: {r['values_sha256']!r},\n" for k,r in sources.items())+'}\n'
    p.write_text(before+'# BEGIN generated source pins\n'+block+'# END generated source pins'+after)

def publish():
    sources=json.loads((ROOT/'sources.json').read_text())
    pins(sources)
    groups={}
    for k,r in sources.items():
        groups.setdefault(r['series'],[]).append(k)
    (ROOT/'groups').mkdir(exist_ok=True)
    rules=['可連網執行 Python 時依 instructions 執行 workflow，完成後交付彩色與黑白 SVG。未執行不可宣稱已查證。','先確認地域層級、年份、期間、單位、分母與指標。條件不明先追問。不得推測缺值或代用相近年。',
           '依 label、years 找分組 JSON，按年份讀 map、csv、source、limit、download。若無法執行程式，直接回傳符合需求的 map 網址。',
           '同指標新年減舊年，百分比差額用百分點。同年不同指標僅並列共同地區，地圖顯示第一項。只接受 same_indicator 或 same_year 允許的配對。',
           '查無精確配對再查 studio/zh.html 與資料卡原站。讀不到原表或授權不明就說明限制。查閱本站節錄不等於即時或獨立查證。']
    opts=dict(gis=BASE+'gis/start.txt',rank=BASE+'rank/index.json',coordinates=BASE+'geo/coordinates.json',question=BASE+'?探究=完整中文問題#map',usage='問題須做網址編碼。僅可使用公開製圖需求。若可執行 Python 可直接將問題當作 flow.zip 的單一參數。',start=BASE+'official/start.html',offline=BASE+'official/offline.zip',workflow=BASE+"official/flow.zip",instructions=BASE+"official/flow.md",rules=rules,selector=BASE+'official/choose.py',built_in=BASE+'studio/zh.html',
              map_index=BASE+'studio/maps.json',source_index=BASE+'studio/catalog.json',
              official=BASE+'official/sources.json',convert=BASE+'official/convert.py',upload=BASE+'?custom=1#map',
              names=BASE+'geo/world-tw.json',finder=BASE+'official/finder.json')
    legacy={k:r for k,r in sources.items() if not k.startswith(('twlocal','wdi'))}
    old={}
    for k,r in legacy.items():
        old[name(r)]=dict(key=k,csv=r['csv'],source=r['source'],map=url(r),compare={
            name(b):url(r,b) for a,b in legacy.items() if a in r['same_year'] or a in r['same_indicator'] and r['year']>b['year']})
    dump('route.json',dict(opts,series=old))
    items=[]
    html={}
    quick=[]
    for group,keys in sorted(groups.items()):
        assert re.fullmatch('[a-z][a-z0-9]*',group)
        records={}
        rows=[]
        for k in sorted(keys,key=lambda k:sources[k]['year'],reverse=True):
            r=sources[k]
            records[r['year']]=dict(r,key=k,map=url(r),label=name(r),recommendation=plan([r]))
            rows.append('<article><strong>'+r['year']+' 年</strong>　<a href="'+url(r)+'">直接製圖</a> · <a download href="../'+k+'.csv">下載 '+str(r['rows'])+' 筆</a> · <a href="'+escape(r['source'])+'">來源</a><br>'+escape(r['limit'])+'<br><small>'+escape(r['agency']+' · '+r['license'])+'</small></article>')
        path='groups/'+group
        parts=[(path,records)]
        if len(records)>6:
            parts=[(path,{y:d for y,d in records.items() if y>='2022'}),
                   (path+'early',{y:d for y,d in records.items() if y<'2022'})]
        for part,years in parts:
            dump(part+'.json',years)
            items.append(dict(label=label(r),unit=r['unit'],years=list(years),url=BASE+'official/'+part+'.json'))
        quick.append('<li><a href="'+BASE+'official/'+path+'.html">'+escape(label(r))+'</a> '+min(records)+'–'+max(records)+'</li>')
        topic='世界各國與經濟體' if r['scope']=='world' else '臺灣縣市' if r['scope']=='county' else '臺灣鄉鎮市區 · 農業' if group[7:8].isdigit() else '臺灣鄉鎮市區 · 人口'
        html.setdefault(topic,[]).append('<li><a href="'+path+'.html">'+escape(r['title'])+'</a>　<small>'+min(records)+'–'+max(records)+' 年</small></li>')
        title=escape(label(r)+'（'+r['unit']+'）')
        page='<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><link rel="stylesheet" href="../guide.css"><a href="../">← 全部指標</a><h1>'+title+'</h1><p>選定年份後，展開「數值處理」可選其他年份或並列同年指標。未列地區不當成零。</p>'+''.join(rows)+'<p><a href="'+group+'.json">完整來源、署名、查核紀錄與製圖網址</a></p></html>'
        (ROOT/(path+'.html')).write_text(page)
    dump('finder.json',dict(opts,external_source_policy=POLICY,comparison=BASE+'?官方=第一份完整名稱&比較=第二份完整名稱#map',series=items))
    summary=f'{len(groups)} 項指標 · {len(sources)} 份年度表 · {sum(r["rows"] for r in sources.values()):,} 筆'
    start=(ROOT/'start.part').read_text().replace('@@POLICY@@',POLICY).replace('@@DATA@@',summary).replace('@@LIST@@',''.join(quick))
    (ROOT/'start.html').write_text(start)
    htmltext='<p>'+summary+'</p>'+''.join('<details><summary>'+t+'（'+str(len(rows))+'）</summary><ul>'+''.join(sorted(rows))+'</ul></details>' for t,rows in sorted(html.items()))
    p=ROOT/'index.html'
    body=p.read_text()
    p.write_text(body[:body.index('<!-- series -->')]+ '<!-- series -->\n'+htmltext+'\n'+body[body.index('<!-- endseries -->'):])

if __name__=='__main__':publish()
