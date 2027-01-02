"""Static teacher and AI views of the same existing geographic figures."""
from collections import defaultdict,Counter
from html import escape as esc
from pathlib import Path
from urllib.parse import urlsplit
from teaching_guide import SITE,load,save
import nature42

OUT=Path('gallery')
BASE=SITE+'gallery/'
GROUPS={'base':'臺灣、世界與區域底圖｜河川、洋流、板塊、玉山等高線',
        'relief':'地形剖面、地震、氣候與降水樣線','physical':'氣候分區、降水分布、尼羅河與板塊震央',
        'climate':'城市氣候與區域對照','people':'人口與高齡化','farm':'農業面積、收量與歷年產量',
        'county':'臺灣各縣市的鄉鎮市區界','town':'單一鄉鎮市區底圖','country':'各國與地區底圖、一級行政區參考界線','admin':'越南一級行政區'}
def absolute(url):
    return url if url.startswith('https://') else SITE+url
def item_url(key):
    return BASE+'item/'+key+'.json'
def card_link(key):
    return BASE+'card/'+key+'.txt'

def ed_sources():
    out=defaultdict(list)
    for r in load('stock41/index.json'):
        out[r['id']].append(r)
    for r in load('atlas45/index.json'):
        out[r['ids'][0]].append(r)
    return set(out)|{'C49','R3901'}

def records():
    by_svg={}
    course=defaultdict(list)
    direct=defaultdict(list)
    for code,fit in load('curriculum_fit.json').items():
        for key in fit['direct']+fit['related']:course[key].append(code)
        for key in fit['direct']:direct[key].append(code)
    outlines=load('outlines/index.json')['cards']
    def add(key,kind,title,links,**meta):
        versions={a:absolute(links[a]) for a in ['svg','bw','practice'] if links.get(a)}
        svg=versions['svg']
        assert svg not in by_svg and key not in by_svg.values()
        by_svg[svg]=key
        data=dict(id=key,title=title,group=kind,**versions,**meta)
        if key in course:data['course_refs']=course[key]
        if key in direct:data['direct_refs']=direct[key]
        return data
    boundaries=load('boundary42/index.json')
    adm=boundaries['areas']
    provenance=boundaries['natural_earth']
    types=Counter(f['properties'].get('Type') or 'missing' for f in load('spatial/plates.geojson')['features'])
    if set(types)!={'missing','subduction'}:raise ValueError('請重核板塊類型')
    plate_note=f"Type 有 {types['subduction']} 筆 subduction（隱沒），另 {types['missing']} 筆空白，無法完整區分邊界運動類型。"
    for k,r in outlines.items():
        group=r['kind'] if r['kind'] in ('country','town','county') else 'base'
        layer={n:r[n] for n in ['geojson'] if n in r}
        if group=='country' and k in adm:
            info=adm[k]
            layer['admin1']={a:info[a] for a in ('url','count','warning','status','effective_date')}
            layer['admin1'].update({a:provenance[a] for a in ('version','source','terms','notice')})
            if k=='VNM':layer['admin1']['current']=item_url('vn-outline')
        if group=='base' and 'v5.1.2' in Path(r['svg'][len(SITE):]).read_text():
            layer['basemap']='定位底圖 Natural Earth 1:50m v5.1.2。'
        if k=='sea':
            layer['coverage']='東南亞 11 國，含東帝汶與鄰區。無國名，並未沿區域邊界裁切。'
        if k=='plates':layer['geojson']=SITE+'spatial/plates.geojson'
        if k=='tw_rivers':layer['geojson']=SITE+'gis/tw-rivers.geojson'
        yield add('map-'+k,group,r['title'],r,edit=r['page'],source=r['credit'],limit=(r['note'] or ('顯示鄉鎮市區界，未提供村里界。' if group=='county' else '定位示意，圖幅可能包含鄰區，不供量距。'))+(plate_note if k=='plates' else '')+{
                      'town':'單一鄉鎮市區外框，無村里界。','country':'國家或地區外框，未附一級行政區界。'
                  }.get(group,''),
                  **layer)
    for r in load('stock41/index.json'):
        k=r['id']
        kind='climate' if k.startswith('CL') else 'farm' if k.startswith('FARM') else 'people'
        s=load('shelf/item/'+k+'.json')
        yield add(Path(r['svg']).stem,kind,r['title'],r,card=k,source=r['source'],csv=s['csv'],edit=r['url'],
                  details=SITE+'shelf/item/'+k+'.json',limit=(s['limit'].replace('降水為該月平均每日量，不能直接相加當月量或年量。','CSV 降水為各月平均日量（mm／日）。圖中長條已乘各月平均天數，表示估計月雨量（mm），勿重複換算。') if kind=='climate' else s['limit']),check=s['quality']['label'])
    for k in ['C49','R3901']:
        s=load('shelf/item/'+k+'.json')
        is_tw=k=='C49'
        title='臺中市各區 65 歲以上戶籍人口比例｜2025 年底' if is_tw else '巴西人口前五州｜2022 年普查'
        edit=load('api/C49-links.json')[0]['url'] if is_tw else load('api/R3901-summary.json')['python_chart']
        yield add(k,'people',title,dict(zip(('svg','bw'),s['ready'])),card=k,source=s['sources'][0],csv=s['csv'],edit=edit,
                  details=SITE+'shelf/item/'+k+'.json',limit=(s['limit'].replace('無區碼及界線','CSV 未附區碼或界線，圖中另配區界') if is_tw else s['limit']),terms=s['terms'] or load('api/ready/'+k+'.json')['terms'])
    for folder in ('atlas45','nature46'):
        for r in load(folder+'/index.json'):
            k=Path(r['svg']).stem
            extra={}
            if folder=='atlas45':
                extra=dict(card=r['ids'][0],details=SITE+'shelf/item/'+r['ids'][0]+'.json')
            title=r['title']+'｜'+'、'.join(r.get('places',[]))+' '+r['period']
            yield add(folder+'-'+k,'climate' if extra else 'relief',title,r,csv=absolute(r['csv']),
                      source=r['source'],metadata=SITE+folder+'/index.json',limit=r['limit'],**extra)
    for k,(title,period,credit,limit,_) in nature42.MAPS.items():
        yield add('nature42-'+k,'physical',title+'｜'+period,dict(svg='nature42/'+k+'.svg',bw='nature42/'+k+'-bw.svg'),
                  source=credit,original=nature42.SOURCES[credit].split(),limit=limit,details=SITE+'nature42/index.html#'+k)
    r=load('stock41/plates.json')
    yield add('plates-events','physical',r['title']+'｜2020–2024 年，規模 6 以上',r,
              source=SITE+'stock41/plates.json',geojson=SITE+'spatial/plates.geojson',events=SITE+'spatial/quakes.geojson',limit=r['limit']+plate_note)
    yield add('tropic','base','臺灣縣市界與北回歸線',dict(svg='stock41/tropic.svg',bw='stock41/tropic-bw.svg'),
              source=outlines['tw-county']['credit'],details=SITE+'stock41/index.html#tw',limit='以北緯 23.44° 示意。')
    farm=load('farm42/index.json')
    for r in farm['charts']:
        years=sorted({str(row['year']) for row in r['rows']})
        yield add('farm42-'+r['id'],'farm',r['title']+'｜'+'、'.join(years)+' 年',r,source=farm['credit'],details=r['url'],
                  metadata=SITE+'farm42/index.json',terms=farm['rights'],limit=r['note'],unit=r['unit'])
    v=load('boundary42/index.json')['VNM_2025']
    for k,version,name in [('numbers',v,'編號圖'),('outline',dict(svg=v['blank'],bw=v['blank_bw']),'空白圖')]:
        yield add('vn-'+k,'admin','越南 2025 年改制後一級行政區｜'+name,version,source=v['source'],
                  geojson=v['url'],details=SITE+'boundary42/index.html#vnm',terms=v['license'],original=[v['dataset']],limit=v['note']+f" 行政新制自 {v['administration_start']} 運作，向量版本生效日 {v['valid_from']}。")
    assert course.keys()<=set(by_svg.values())

def compact(name,lines):
    """Bound the index itself, including pointers to deeper pages."""
    def write(slug,items):
        text='\n'.join(items)+'\n'
        if len(text.encode())>2048:raise ValueError(slug)
        (OUT/slug).write_text(text)
        return BASE+slug
    depth=0
    while True:
        parts=[];buf=[];size=0
        for title,url in lines:
            line=title+' '+url
            if size+len(line.encode())+1>2048:
                parts.append(buf);buf=[];size=0
            buf.append((title,line));size+=len(line.encode())+1
        parts.append(buf)
        if len(parts)==1:return write(name+'.txt',[line for _,line in buf])
        lines=[]
        for i,part in enumerate(parts):
            ref=write(f'{name}-{depth}-{i}.txt',[line for _,line in part])
            lines.append((part[0][0]+' ～ '+part[-1][0],ref))
        depth+=1
        if depth>4:raise ValueError(name)

def publish():
    for folder in ('item','card'):(OUT/folder).mkdir(exist_ok=True,parents=True)
    records_by_id={};groups=defaultdict(list);cards=defaultdict(list)
    for r in records():
        k=r['id']
        assert k not in records_by_id
        records_by_id[k]=r
        groups[r['group']].append(r)
        if 'card' in r:cards[r['card']].append(r)
        save(OUT/'item'/(k+'.json'),r)
    def row(r):return r['title'],item_url(r['id'])
    assert set(cards)==ed_sources()
    for k,rows in cards.items():compact('card/'+k,[row(r) for r in rows])
    start=['GeoTeachAI 現成圖庫｜svg 主圖、bw 黑白、practice 練習。csv 原值、geojson 圖層、edit 重新製圖。未列即未附。',
           'course_refs 含全部課綱參考，direct_refs 為可直接讀圖的子集。其餘為輔助。原圖署名及授權見圖中註記與來源。']
    for group,title in GROUPS.items():
        rows=groups[group]
        if group=='town':
            cities=defaultdict(list)
            for r in rows:cities[r['title'][:3]].append(row(r))
            assert len(cities)==22
            lines=[(city,compact('town-'+str(i),lines)) for i,(city,lines) in enumerate(sorted(cities.items()))]
        else:
            lines=[row(r) for r in rows]
            if group=='country':
                lines=sorted((r['id'][4:]+' '+r['title'],item_url(r['id'])) for r in rows)
        if group=='climate':
            lines.insert(0,('臺灣 25 站常年值｜新竹期間不同，請按站別讀取。',SITE+'inquiry/normal.csv'))
        if group=='farm':
            lines.insert(0,('落花生與芒果 2021–2025 鄉鎮種植面積及收量（不含收穫面積）',SITE+'inquiry/1.txt'))
        start.append(title+' '+compact(group,lines))
    by_stage=defaultdict(list)
    reviews=load('curriculum_fit.json')
    for lesson in load('api/lessons.json')['items']:
        code=lesson['code']
        fit=reviews[code]
        status='直接讀圖' if fit['direct'] else '輔助讀圖' if fit['related'] else '尚缺適用現成圖'
        lines=[(code+'｜'+status+'。'+fit['reason'],lesson['page'])]
        # Keep the scope note and the reviewed order even on plain-text clients.
        for role,label in [('direct','直接讀圖'),('related','輔助讀圖')]:
            lines.extend((label+'｜'+records_by_id[k]['title'],item_url(k)) for k in fit[role])
        path=compact('lesson-'+Path(lesson['page']).stem,lines)
        by_stage[lesson['stage']].append((code+' '+lesson['content']+'（'+status+'）',path))
    # Old split pages should point to the reviewed set, never the discarded pairings.
    for name in ('lesson-Ab-II-1','lesson-G-Ca-IV-2'):
        for n in (0,1):
            compact(f'{name}-0-{n}', [('課綱配圖已逐條重審，查看適用範圍', BASE+name+'.txt')])
    start.append('依課綱代碼查圖與適用限制 '+compact('lessons',[(s,compact('stage-'+str(i),lines)) for i,(s,lines) in enumerate(by_stage.items())]))
    start.insert(1,'氣候、洋流、地形、板塊、人口標準圖 '+SITE+'standard/start.txt')
    start.extend(['完整 JSON '+BASE+'index.json','教師找圖 '+BASE+'index.html'])
    (OUT/'start.txt').write_text('\n'.join(start)+'\n')
    save(OUT/'index.json',dict(guide=BASE+'start.txt',groups=GROUPS,items=list(records_by_id.values())))
    write_html(groups)

def write_html(groups):
    lessons={l['code']:l for l in load('api/lessons.json')['items']}
    def link(url,label):
        href='../'+url[len(SITE):] if url.startswith(SITE) else url
        return '<a href="'+esc(href)+'">'+esc(label)+'</a>'
    sections=[]
    for code,title in GROUPS.items():
        cards=[]
        for r in groups[code]:
            codes=r.get('course_refs',[])
            tags=' '.join([r['id'],r.get('card',''),title]+[lessons[k]['content'] for k in codes])
            links=[link(r[a],label) for a,label in [('svg','彩色圖' if 'bw' in r else '底圖'),('bw','黑白版'),
                ('practice','學生練習'),('csv','CSV'),('geojson','圖層'),('edit','調整製圖')] if r.get(a)]
            refs=' '.join(link(lessons[x]['page'],x+('（直接）' if x in r.get('direct_refs',[]) else '（輔助）')) for x in codes)
            notes=' '.join(esc(r.get(a) or '') for a in ('limit','check','terms'))
            if 'admin1' in r:
                extra=r['admin1']
                links.append(link(extra['url'],'一級區界參考（'+str(extra['count'])+'）'))
                notes+=' '+esc(extra['notice'])+' '+link(extra['source'],'一級區界來源 v'+extra['version'])
                notes+=' '+esc(extra['warning'] or '使用前須確認版本與行政區代碼。')
                if extra.get('current'):links.append(link('https://hch-stack.github.io/GeoTeachAI/boundary42/index.html#vnm','改制後 34 區'))
            if 'basemap' in r:notes+=' '+esc(r['basemap'])
            if 'coverage' in r:notes+=' '+esc(r['coverage'])
            origin=r['source']
            source=link(origin,'資料來源') if isinstance(origin,str) and origin.startswith('https://') else esc(str(origin))
            more=' '.join(link(r[a],'取用說明') for a in ('details','metadata') if r.get(a))
            cards.append(f'<article data-tags="{esc(tags)}"><h3>{esc(r["title"])}</h3><div>{ " ".join(links) }</div>'
                         +('<small>課綱參考　'+refs+'</small>' if refs else '')
                         +f'<details><summary>來源與限制</summary><p>{notes}</p><p>{source} {more} {link(item_url(r["id"]),"JSON")}</p></details></article>')
        sections.append(f'<details class="group" id="{code}"><summary>{esc(title)} <span>{len(cards)}</span></summary>'+''.join(cards)+'</details>')
    (OUT/'index.html').write_text(Path('gallery.part').read_text().replace('@@CARDS@@','\n'.join(sections)))
