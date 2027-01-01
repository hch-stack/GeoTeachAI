"""Generate HTML from the reviewed packets, without a second set of hand-edited data."""
from collections import defaultdict
from html import escape
from pathlib import Path
import json
from core_build import read,base,save

ROOT=Path('tables')
LABELS=dict(name='行政區',code='代碼',period='期間',population='年底人口',age65='65歲以上',age0_14='0–14歲',age15_64='15–64歲',
    senior_pct='高齡占比 (%)',dependency_ratio='扶養比（每百人）',month='月份',mean_C='月均溫 °C',years_used='有效年數',
    births='出生登記',deaths='死亡登記',natural_change='自然增減',move_in='遷入',move_out='遷出',net_moves='淨遷移',
    density='人口密度',area_km2='面積 km²',original_name='原名',economy='經濟體代碼',line='折線圖',compare='兩期比較',
    climate='降水與高低溫',wet_days='雨日')
NOTES={
'nature':'地形沿線取樣。用距離與高差看起伏，無法據此確認精確山頂或地質成因。',
'climate':'1991–2020 單站逐月均溫。請核對座標與有效年數。',
'baseline':'1961–1990 與 1991–2020 同站逐月比較。差值為後期減前期，不能推論原因。',
'weather':'1991–2020 完整觀測月。降水量含雪水當量，雨日門檻為每日 1 mm。',
'weatherplus':'增補測站的降水與溫度，按月列出有效年數。測站不能代表整個地區。',
'profiles':'分經濟體查人口、都市化、農地、電力與經濟。跨年比較須注意物價與定義。',
'regions':'世界銀行彙總。區域與次區域有重疊，不可直接相加或平均各國比率。',
'world':'按指標查不同經濟體與年份。只比較相同單位、年份及口徑的有效值。',
'taiwan':'查月登記或年底密度。月份與年份不同，不可直接加總。',
'annual':'全年登記，淨遷移為遷入減遷出，自然增減為出生減死亡。數量差不是比率。',
'ages':'年底戶籍人口。65 歲以上占全體的比例與每百名工作年齡人口的扶養比使用不同分母。',
'cases':'按範例說明核對地區、抽樣與適用範圍，避免將少量樣本推論為整體。'}
def link(url,title):
    return '<a href="'+escape(url)+'">'+escape(title)+'</a>'
def page(name,title,body):
    path=ROOT/(name+'.html')
    body='\n'.join(line.rstrip() for line in body.split('\n'))
    path.write_text('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'｜GeoTeachAI</title><link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="plain.css"><main><nav><a href="../">GeoTeachAI</a>　<a href="index.html">全部資料表</a>　<a href="../comparedata/index.html">跨年與跨區比較</a></nav><h1>'+escape(title)+'</h1>'+body+'</main></html>',encoding='utf8')
def table(headers,rows):
    # HTML permits omitting </td> before the next cell or the end of a row.
    return '<div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+escape(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+('缺值' if v is None or v=='' else escape(str(v))) for v in row)+'</tr>\n' for row in rows)+'</tbody></table></div>'
def content(c,d):
    if isinstance(d,list):
        fields=list(d[0])
        assert all(set(r)==set(fields) for r in d)
        return [LABELS.get(f,f) for f in fields],[[r[k] for k in fields] for r in d]
    return d.get('labels') or [LABELS.get(k,k) for k in d['fields']],d['rows']
def make(c,groups,economies):
    g=c['group']
    d=read(c['json'].removeprefix(base))
    headers,rows=content(c,d)
    assert len(rows)==c['count'] and all(len(r)==len(headers) for r in rows)
    if g=='world':
        headers=['經濟體']+headers
        rows=[[economies[r[0]]]+r for r in rows]
    info=[c['id'],c['period'],c['unit'],str(len(rows))+' 筆']
    if 'lat' in c:info.append(f"緯度 {c['lat']}　經度 {c['lon']}")
    body='<p>'+link(g+'.html',groups[g])+' · '+escape(' · '.join(info))+'</p><p>'+escape(c['limit'])+'</p>'
    body+='<p>'+'　'.join([link(c['csv'],'下載 CSV'),link(c['json'],'完整 JSON')]+[link(url,'來源 '+str(i)) for i,url in enumerate(c.get('sources',[c['source']]),1)])+'</p>'
    if g in ('annual','ages'):
        body+='<p>只畫單一縣市時，在下方製圖網址加上 &amp;county=完整縣市名。'+link(base+'explore/'+c['period']+'.html','依縣市取得各區數值與製圖連結')+'。人數用分級符號圖，比例用分層設色圖。</p>'
    if c['charts']:
        body+='<p>用 Python 製圖　'+'　'.join(link(url,c.get('indicators',{}).get(k,LABELS.get(k,k))) for k,url in c['charts'].items())+'</p>'
    if 'comparison' in c:
        body+='<h2>同站比較</h2><p>溫度單位 °C。兩期皆為同一資料系列。'+link(c['paired_id']+'.html','查後期資料')+'</p>'+table(['月','1961–1990','1991–2020','後期減前期','前期有效年','後期有效年'],c['comparison']['rows'])
    elif 'paired_id' in c:body+='<p>'+link(c['paired_id']+'.html','查看兩期溫差')+'</p>'
    if isinstance(d,dict) and d.get('definition'):body+='<p>'+escape(d['definition'])+'</p>'
    body+='<h2>完整數值</h2>'+table(headers,rows)
    credit=[c['license']]
    for obj in (c,d):
        if isinstance(obj,dict):
            for k in ('credit','method','limitations','version'):
                if obj.get(k):credit.append(str(obj[k]))
    body+='<p>'+escape(' · '.join(dict.fromkeys(credit)))+'</p>'
    page(c['id'],c['title'],body)
def overview():
    """One small, reproducible example for each category, with the complete table one click away."""
    ROOT.mkdir(exist_ok=True)
    examples={'nature':'NAT016','climate':'TN-JA000047662','baseline':'TB-JA000047662',
              'taiwan':'TWPD2024','annual':'TWA2025','ages':'AGE2025','weather':'WX-ASN00014015',
              'weatherplus':'WX-RSM00030823','regions':'ZONE-AFE','world':'WB-SP.POP.TOTL',
              'profiles':'REGIND','cases':'CASE-HERD'}
    rows={r[0]:r[1] for r in read('core/search.json')}
    items=[]
    for group,key in examples.items():
        c=next(c for c in read('core/'+rows[key]+'.json') if c['id']==key)
        d=read(c['json'].removeprefix(base))
        if group=='baseline':
            m,a,b,diff,n,q=c['comparison']['rows'][0]
            value=f'東京 1 月平均氣溫，1961–1990 年 {a} °C，1991–2020 年 {b} °C，後期減前期 {diff:+.2f} °C。'
        elif group in ('weather','weatherplus'):
            value='、'.join(f'{m} 月 {v} mm（{n} 年）' for m,v,*_,n in d['rows'] if m in (1,7))+'。平均月降水量，含雪水當量。'
        elif group=='climate':
            value='東京 7 月平均氣溫 '+str(d['rows'][6][1])+' °C。'
        elif group=='nature':
            z=[r[3] for r in d['rows']]
            value=f'沿線取樣點最低 {min(z)} 公尺，最高 {max(z)} 公尺，非精確山頂高度。'
        elif group in ('profiles','regions'):
            value='、'.join(f'{r[0]} 年 {r[1]:,} 人' for r in d['rows'] if r[0] in (2010,2020,2024))+'。世銀年中人口。'
        elif group=='world':
            j=d['fields'].index('2020')
            value='2020 年巴西年中人口 '+next(r[j] for r in d['rows'] if r[0]=='BRA')+' 人。'
        elif group=='cases':
            _,total,parts,gap=next(r for r in d['rows'] if r[0]=='豬')
            value=f'豬隻市列 {total:,} 頭，區列合計 {parts:,} 頭，相差 {gap:,} 頭。差異原因未核實。'
        else:
            r=next(r for r in d if r['name']=='新北市平溪區')
            if group=='ages':
                value=f"新北市平溪區高齡占比 {r['age65']}/{r['population']}＝{r['senior_pct']}%，扶養比 {r['dependency_ratio']}。"
            elif group=='annual':
                value=f"新北市平溪區全年自然增減 {r['natural_change']} 人，淨遷移 {r['net_moves']} 人。"
            else:value=f"新北市平溪區年底戶籍人口 {r['population']} 人。"
        items.append(dict(group=group,title=c['title'],period=c['period'],example=value,html=c['html'],
                          sources=c.get('sources',[c['source']]),charts=c['charts'],limit=c['limit']))
    save(ROOT/'summary.json',items)
    return '<details><summary>按主題讀取數值範例與製圖連結</summary>'+''.join(
        '<p>'+link(i['html'],i['title'])+' · '+escape(i['period'])+'<br>'+escape(i['example'])+
        ('　'+link(i['charts'].get('compare') or next(iter(i['charts'].values())),'製圖') if i['group'] in ('baseline','weather','weatherplus','ages','nature','climate') else '')+'</p>'
        for i in items)+'</details>'

def publish():
    ROOT.mkdir(exist_ok=True)
    idx=read('core/index.json')
    economies=read('library/data/world/economies.json')
    by=defaultdict(lambda:defaultdict(list))
    cards={}
    for batch in idx['batches']:
        for c in read(batch['url'].removeprefix(base)):
            key=c['id']
            assert key not in cards and Path(key).name==key
            make(c,idx['groups'],economies)
            by[c['group']][c['theme']].append((key,c['title']))
            cards[key]=base+'tables/'+key+'.html'
    catalog=read('api/cards.json')
    original=read('api/tables.json')['tables']
    links={k:v['url'] for k,v in catalog.items()}
    assert not cards.keys() & links.keys()
    output=dict(entry=base,summary=base+"tables/summary.json",topics=[],compare=base+'comparedata/index.json',cards=base+'tables/cards.json',
                note='html 含完整數值或來源線索。只有標記可試算的卡有數值。缺值不可視為零。')
    save(ROOT/'cards.json',{**cards,**links})
    home='<p>按主題找原值、來源與圖表。手機可左右捲動表格。缺值不等於零。</p>'
    home+='<p>'+link('../comparedata/population.html','各國與區域人口比較')+'　'+link('../comparedata/brazil.html','巴西兩來源查證')+'　'+link('index.json','AI 索引')+'</p>'
    home+=overview()
    for g,label in idx['groups'].items():
        themes=by[g]
        n=sum(map(len,themes.values()))
        note=NOTES[g]
        home+='<section><h2>'+link(g+'.html',label)+' · '+str(n)+'</h2><p>'+note+'</p></section>'
        output['topics'].append(dict(group=g,label=label,count=n,note=note,html=base+'tables/'+g+'.html',json=base+'core/'+g+'.json'))
        body='<p>'+note+'</p>'
        for i,(theme,entries) in enumerate(themes.items()):
            items='<ul>'+''.join('<li>'+link(k+'.html',t+' · '+k)+'</li>' for k,t in entries)+'</ul>'
            if n>350:
                sub=g+'-section-'+str(i)
                page(sub,label+' · '+theme,'<p>'+link(g+'.html',label)+'　'+note+'</p>'+items)
                body+='<p>'+link(sub+'.html',theme+'（'+str(len(entries))+'）')+'</p>'
            else:body+='<h2>'+escape(theme)+'</h2>'+items
        page(g,label,body)
    original_tables={v['card'] for v in original}
    home+='<h2>原始目錄</h2><p>'+str(len(catalog))+' 張卡中有 '+str(len(original_tables))+' 張含完整試算表。其他卡片提供來源、取用或查詢說明。</p>'
    output['original']=[]
    for t in read('index.json')['topics']:
        slug=Path(t['file']).stem
        entries=[(k,c) for k,c in catalog.items() if c['topic']==slug]
        target='original-'+slug
        home+=link(target+'.html',t['topic'])+'　'
        page(target,t['topic'],'<ul>'+''.join('<li>'+link(c['url'],c['title']+' · '+k)+('　可試算' if k in original_tables else '　來源指引')+'</li>' for k,c in entries)+'</ul>')
        output['original'].append(dict(topic=t['topic'],html=base+'tables/'+target+'.html',count=len(entries)))
    assert sum(t['count'] for t in output['original'])==len(catalog)
    page('index','按主題查完整資料表',home)
    save(ROOT/'index.json',output)
    return [base+p.as_posix() for p in sorted(ROOT.glob('*.html'))]
