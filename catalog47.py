"""Full-catalog quick paths, built only from the published shelf records."""
from collections import defaultdict, Counter
from pathlib import Path
from html import escape
from teaching_guide import SITE, load, save
from find43 import link, section
from routes41 import LABELS
from wdi47 import LABELS as WDI

ROOT=SITE+'quick/'
POLICY='核對範圍、期間、單位與原始來源。缺值不等於零。僅來源請至原站查詢，勿由其他指標代填。'
LABEL={**LABELS,'density':'人口密度','wet_days':'雨日','climate':'氣候圖','compare':'兩期比較'}
STATIONS={'climate','baseline'}

def plot_label(group,key):
    if key=='line':
        return '高程剖面' if group=='nature' else '逐月均溫'
    if key=='climate' and group in ('weather','weatherplus'):return '月降水與平均日高低溫'
    if key in LABEL:
        return LABEL[key]
    return WDI['WB-'+key]['zh']

def brief(key,meta,title):
    c=load('shelf/item/'+key+'.json')
    grade=c['quality']['code']
    item=dict(id=key,title=title,status=c['status'],period=c['period'],quality=grade,
              source=c['sources'][0],settings=meta['url'],menu=c['browser']['menu'],
              chart=c['browser']['chart'],default_url=c['browser']['default_url'])
    if c['csv']:
        item.update(csv=c['csv'],values=SITE+'digest/'+key+'.html')
    if key.startswith(('CL','FARM')):
        item['quick']=ROOT+key+'.html'
    if grade in ('D','E'):
        item['details']=c['page']
    else:
        plots=c['settings']['plots']
        if plots:
            item['plots']={plot_label(meta['group'],k):v for k,v in plots.items()}
        elif c['settings']['charts']:
            item['plots']={x['title']:x['url'] for x in c['settings']['charts']}
    return item

def show(row,legend):
    links=[link(row['source'],'原始來源')]
    for key,label in [('values','讀數值'),('csv','CSV'),('quick','專題速查'),('details','資料卡')]:
        if key in row:
            links.append(link(row[key],label))

    plots=row.get('plots',{})
    if plots:
        actions=' '.join(link(url,label) for label,url in plots.items())
        if len(plots)>2:
            actions=f'<details><summary>選擇圖表（{len(plots)}）</summary><div>{actions}</div></details>'
        links.append(actions)
    links.append('<details><summary>查證與 AI 選圖</summary>'+link(row['settings'],'查證紀錄')+' '+link(row['menu'],'製圖選單 JSON')+'</details>')
    desc=' · '.join(filter(None,[row['id'],row['period'],row['chart'] if plots else row['status'],legend[row['quality']]]))
    return '<article><h2>'+escape(row['title'])+'</h2><small>'+escape(desc)+'</small><div>'+' '.join(links)+'</div></article>'

def mini(slug,rows):
    # A complete page of labels and actionable URLs, independent of scripts.
    root=Path('quick/short')
    root.mkdir(exist_ok=True)
    dest=root/(slug+'.json')
    from lite_cards import size
    data=[dict(id=r['id'],title=r.get('title_zh') or r['title'],menu=r['menu']) for r in rows]
    for r in data:
        m=load(r['menu'][len(SITE):])
        if 'lite' in m:
            r['lite']=m['lite']
            if size(data)>4096:r.pop('lite')
    save(dest,data)
    if dest.stat().st_size>4096:raise ValueError('精簡目錄須再分頁 '+slug)
    return SITE+str(dest)

def publish(cards,page):
    groups=load('shelf/index.json')['groups']
    legend=load('guide/quality.json')['legend']
    areas={r[0]:r[3] for r in load('core/search.json')}
    names=load('place-names.json')
    grouped=defaultdict(list)
    for key,c in cards.items():
        g=c['group']
        if g=='world':continue # Existing bilingual WDI topic tree
        area=areas.get(key,'')
        title=c['title']
        if g in STATIONS:
            title=' · '.join(filter(None,[names['regions'].get(area,area),names['stations'].get(key),title]))
        grouped[g].append((area,key,title))
    index={}
    menu=defaultdict(list)
    for group,meta in groups.items():
        title=meta['title']
        size=meta['count']
        if group=='world':
            index[group]=dict(title=title,count=size,html=ROOT+'world.html',index=ROOT+'world.json')
        else:
            items=sorted(grouped[group])
            assert len(items)==size
            slug='cat-'+group
            chunks=[]
            for n in range(0,size,10):
                batch=items[n:n+10]
                rows=[brief(k,cards[k],t) for _,k,t in batch]
                def name(entry):
                    area,key,t=entry
                    return t.split('｜')[0][:20] if group in STATIONS or area else key+' '+t[:9]
                label=name(batch[0])+(' ～ '+name(batch[-1]) if len(batch)>1 else '')
                chunk=slug+'-'+str(n//10+1)
                save('quick/'+chunk+'.json',rows)
                body=[show(r,legend) for r in rows]
                body.append(link(ROOT+chunk+'.json','本頁 JSON'))
                url=page(chunk,title+' · '+str(n+1)+'–'+str(n+len(rows)),POLICY,body,slug)
                chunks.append(dict(label=label,mini=mini(chunk,rows),html=url,index=ROOT+chunk+'.json',count=len(rows)))
            segments=[]
            # Keep station directories short enough for small-context readers.
            body=[]
            for i in range(0,len(chunks),30):
                subset=chunks[i:i+30]
                links=[link(x['html'],x['label']) for x in subset]
                if len(chunks)>30:
                    sub=slug+'-list'+str(i//30)
                    save('quick/'+sub+'.json',subset)
                    label=subset[0]['label'].split(' ～ ')[0]+' ～ '+subset[-1]['label'].split(' ～ ')[-1]
                    u=page(sub,title,label,[section('選擇測站範圍',links),link(ROOT+sub+'.json','本段 JSON')],slug)
                    segments.append(dict(label=label,html=u,index=ROOT+sub+'.json',count=sum(x['count'] for x in subset)))
                    body.append(link(u,label))
                else:
                    body.append(section('選擇資料範圍',links))
            if len(chunks)>30:
                body=[section('依國家或地區英文名稱排序',body)]
            save('quick/'+slug+'.json',segments or chunks)
            url=page(slug,title,f'{size:,} 張資料卡，依各頁首末筆排列。',body+[link(ROOT+slug+'.json','分頁 JSON')],'catalog')
            index[group]=dict(title=title,count=size,html=url,index=ROOT+slug+'.json',segmented=bool(segments))
        menu[group.startswith('original-')].append(link(index[group]['html'],title+f' · {size:,}'))
    counts=Counter(load('guide/quality.json')['cards'].values())
    note=f"共 {len(cards):,} 張，有 CSV {len(cards)-counts['D']-counts['E']:,} 張、僅來源 {counts['D']:,} 張、需連線 {counts['E']} 張。"
    guide='優先讀 mini 精簡清單，按每卡 menu 讀製圖建議與限制，依 labels 選同鍵 routes。未列出指定條件則回報缺口。先選 groups 的 index，再選分頁 index。若 segmented 為真，先選測站區段再讀其 index。世界指標依 topic 開 url 查年份。其餘讀 values、source、settings，僅用相符的 plots。settings 含全部來源與查證範圍。'
    from source_policy import POLICY as source_policy
    save('quick/catalog.json',dict(start=ROOT+'start.txt',external_source_policy=source_policy,guide=guide+POLICY+'清單或選單有 lite 時可讀 2 KiB 短卡。',legend=legend,groups=index))
    page('catalog','跨主題速查',note,[section('核心資料',menu[False]),section('其他主題',menu[True]),
         link(SITE+'directory.html','改用關鍵字搜尋'),link(ROOT+'catalog.json',' 全庫 JSON')])
