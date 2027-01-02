"""One derived catalogue. URLs and values come from the existing registries."""
from source_policy import SHORT
from collections import defaultdict
import routes41, related41, alternatives42
from pathlib import Path
from teaching_guide import SITE, load, save

ROOT = SITE + 'shelf/'
POLICY = '現成圖、製圖設定、圖層和原表可依需要選用。適用性取決於範圍、期間、指標、單位與分母。資料缺漏或版本不同會限制推論。'
CAUTION = '同源備份不算獨立查證。版本日期不等於查證日。候選來源不可代填。圖層選錄不全，空白不等於零。'
METHODS = {
    'annual':'出生與死亡按登記年計，用分級符號圖比較總數，勿解讀為出生率。遷移可重複登記。',
    'ages':'比較高齡占比用分層設色圖。分母為同區年底戶籍人口，跨區合計須先加總人數再算比例。',
    'nature':'依取樣距離畫剖面，先確認方向與解析度。剖面無法代表整個區域。',
    'world':'先核對指標、同年非空值及經濟體範圍。跨年比較需固定分級與共同樣本。',
    'profiles':'比較同一指標的歷年變化。保留缺年，避免跨單位相加。',
    'regions':'核對區域成員與加權方式。避免將區域總計和成員重複累加。',
    'taiwan':'先確認鄉鎮界線年份。總量與比率分開比較，避免用面積大小推論人口。',
    'climate':'比較同一測站及相同月份，注意缺測和遷站。測站不代表整座城市。',
    'weather':'月均溫和月降水量分軸比較。先核對各月有效年數及降水日定義。',
}
METHODS.update(baseline=METHODS['climate'], weatherplus=METHODS['weather'])
SPECIAL = {
    'C60':'氣象署原表另列月均溫。比較臺北及高雄請核對常年期與站號，1991–2020 年舊高雄站為 467440。',
    'C49':'以 65 歲以上人數除以同區年底人口。與 AGE2025 同源，不可視為獨立核實。',
    'G-WB5104':'長期平均年降水深度不可解讀成查詢年份的實際年降水量。',
    'C02':'跨區比較請使用同年、同級距的 65 歲以上人口占比，缺值不列排名。'
}
TOWN = {'ages','annual'}
EXAMPLES = {'C49':['AGE2025','TWA2025','C02'], 'C02':['C49'], 'G-WB5104':['C60']}


def suggestions(key, group, card, terms, layers, titles):
    related, maps, tips = [], {}, []
    if group in TOWN:
        year=int(key[-4:])
        related.append(('AGE' if group=='annual' else 'TWA')+str(year))
        related.extend(key[:-4]+str(y) for y in (year-1,year+1))
        maps['鄉鎮市區界（2025 年簡化界線）']=SITE+'gis/town.geojson'
        if key=='AGE2025':
            related.insert(0,'C49')
    if card.get('paired_page'):
        related.append(card['paired_page'].split('id=')[-1].split('&')[0])
    if group=='world':
        maps['國界（按代碼核對，非所有經濟體都有圖形）']=SITE+'gis/world.geojson'
    if group=='nature':
        maps['世界陸海剖面樣點']=layers['profiles']['url']
    if key=='C49':
        maps['臺中市空白區界（無答案）']=SITE+'outlines/svg/county-66000.svg'
    if key=='C60':
        maps['臺灣氣象站（須再核對站號及時期）']=SITE+'gis/tw-weather.geojson'
    related.extend(EXAMPLES.get(key,[]))
    for t in terms:
        tips.append(dict(topic=t['term'], method=t['method'], limit=t['note'], explore=t['related']))
        related.extend(t['cards'])
        for layer in t['layers']:
            v=layers[layer]
            maps[v['title']]=v['url']
    related=[i for i in dict.fromkeys(related) if i in titles and i!=key][:4]
    method=SPECIAL.get(key) or METHODS.get(group) or (tips[0]['method'] if tips else
        ('請先查原始資料的期間、地區與單位，取得原值再選方法。' if card.get('access') in ('source','live')
         else '核對期間與單位後再比較。缺值保留空白，不依空間相關推論因果。'))
    return dict(method=method, topics=tips, related=[dict(id=k,title=titles[k],url=ROOT+'item/'+k+'.json') for k in related],
                layers=maps, layer_notes=SITE+'gis/start.txt')


def publish():
    for name in ['item','groups','local']:
        Path('shelf/'+name).mkdir(parents=True,exist_ok=True)
    cards=load('api/cards.json')
    core=load('core/index.json')
    for batch in core['batches']:
        for row in load(batch['url'].removeprefix(SITE)):
            assert row['id'] not in cards
            cards[row['id']]=row
    answers=load('answers/cards.json')
    quality=load('guide/quality.json')
    guide=load('guide/topics.json')
    outlines=load('outlines/index.json')['cards']
    assert cards.keys()==answers.keys()==quality['cards'].keys()
    titles={k:v['title'] for k,v in cards.items()}
    terms=defaultdict(list)
    for t in guide['terms']:
        for k in t['cards']:
            terms[k].append(t)
    candidates=load('review/second.json')
    charts=defaultdict(list)
    import selection50, library_contract
    registry={}
    for entry in load('api/charts.json'):
        registry[entry['url']]=entry['params']
        charts[entry['params']['id']].append(dict(title=entry['title'],url=entry['url']))
    maps=load('studio/maps.json')
    stats=load('api/stat-all.json')
    assert stats.keys()<=maps.keys()
    overlays=defaultdict(list)
    for slug,m in maps.items():
        item={k:m[k] for k in ('title','year','area','url','method','layers')}
        if slug in stats:
            assert stats[slug]['id']==m['id']
            item['stat']=stats[slug]['url']
        overlays[m['id']].append(item)
    static={k:[SITE+k+'.svg',SITE+k+'-bw.svg'] for k in ['C49','R3901']}
    import figure_library
    gallery_ids=figure_library.ed_sources()
    county_rows=load('library/data/annual/TWA2025.json')
    counties=sorted({r['name'][:3] for r in county_rows})
    assert len(counties)==22
    quick=['臺灣鄉鎮製圖。只畫單一縣市時保留 county 及完整縣市名。先讀當年縣市表核對來源，不用 studio 搜尋文字代替製圖連結。',
           '範圍 '+'、'.join(counties),'總量用分級符號圖，比例用分層設色圖。']
    for year in range(2025,2017,-1):
        quick.append(f'{year} 各縣市原值與逐項連結 {ROOT}local/TWA{year}.txt')
        for kind,label,metric in [('TWA','出生登記','births'),('TWA','死亡登記','deaths'),('AGE','高齡占比','senior_pct'),('AGE','高齡人數','age65')]:
            url=cards[kind+str(year)]['charts'][metric]
            quick.append(label+'（例） '+url+'&county=臺南市')
    Path('shelf/towns.txt').write_text('\n'.join(quick)+'\n')
    stock=load('stock41/index.json')
    routes41.publish(cards,outlines,stock)
    printed=defaultdict(list)
    for r in stock:
        assert r['id'] in cards
        printed[r['id']].append(r)
    alternatives=defaultdict(list)
    for entry in alternatives42.publish():
        for k in entry['cards']:
            assert k in cards
            alternatives[k].append({f:entry[f] for f in ['title','use','limit','url']})
    compare=related41.links()
    assert compare.keys()<=cards.keys()
    import wdi47, check_wdi48, wdi49
    comparisons=load("guide/cross49.json")["cards"]
    rules=check_wdi48.recommendations()
    geo={r[0] for r in load('geo/world.json') if not r[0].startswith('_')}
    if set(rules)!={k for k in wdi47.LABELS if not cards[k]['charts']}:
        raise ValueError('請複核沒有預設圖的指標清單')
    groups=defaultdict(list)
    directory={}
    for key,a in answers.items():
        c=cards[key]
        group=a['group']
        grade=quality['cards'][key]
        sources=c.get('links') or c.get('sources') or [c['source']]
        settings=dict(plots=c.get('charts',{}) if 'group' in c else {},charts=charts[key],maps=overlays[key])
        ready=static.get(key,[])
        has_plot=any(settings.values()) or key in wdi49.EXTRA
        status={'D':'僅來源','E':'需連線'}.get(grade,'現成圖' if ready else '可製圖' if has_plot else '有數據')
        if key=='R3901':
            status='現成前五州圖，完整資料需連線'
        if key=='G-WB5104':
            status='另附製圖節錄，原卡僅來源'
        url=ROOT+'item/'+key+'.json'
        groups[group].append((key,titles[key],status,url))
        directory[key]=dict(title=titles[key],status=status,group=group,url=url)
        record=dict(id=key,title=titles[key],status=status,period=c.get('period'),unit=c.get('unit'),
                    rows=a['rows'],read=a['url'],page=c.get('page') or c['url'],sources=sources,
                    quality=dict(code=grade,label=quality['legend'][grade],proof=quality['evidence'].get(key)),
                    limit=c.get('limit') or '請向原站核對適用期間、範圍及授權。',
                    terms=c.get('license') or c.get('terms'),csv=c.get('csv'),ready=ready,
                    recommend=suggestions(key,group,c,terms[key],guide['layers'],titles),
                    fallback=c.get('html') or c.get('url'),caution=CAUTION)
        if key in wdi47.LABELS:
            z=wdi47.LABELS[key]
            directory[key]['title_zh']=z['zh']
            record.update(title_zh=z['zh'],keywords=z['keywords'],quick=SITE+'quick/'+key+'.html')
            if key in rules:
                assessment=check_wdi48.assess(load('library/data/world/'+key+'.json'),rules[key],geo)
                assessment['coverage_fields']=['year','non_null','mapped','distinct_mapped']
                record['chart_review']=assessment
            wdi49.publish(c,record,comparisons)
            if 'note' in z:
                record['reading_note']=z['note']
        if key=='G-WB5104':
            record.update(period='長期平均（2022 資料欄）',unit='毫米／年',fallback=SITE+'rain.html',
                          limit=SPECIAL[key],terms='World Bank WDI · FAOSTAT · CC BY 4.0')
        if key in alternatives:
            record['recommend']['options']=alternatives[key]
        if key in printed:
            record['editions']=printed[key]
        if key in compare:
            record['recommend']['references']=compare[key]
        if group in TOWN:
            record['county_links']=ROOT+'local/'+key+'.txt'
            lines=[titles[key]+'｜選縣市讀各區數值與當地製圖連結。']
            for county in counties:
                lines.append(f'{county} {SITE}explore/{key[-4:]}-{county}.html')
            Path('shelf/local/'+key+'.txt').write_text('\n'.join(lines)+'\n')
        if key in candidates:
            candidate=candidates[key]
            if candidate['url'] not in sources and not candidate['independent_verified']:
                record['candidate']={k:candidate[k] for k in ('provider','url','scope','origin_status','independent_verified')}
        # Rendering options come last so small readers see scope and evidence first.
        record['settings']=settings
        record['limit']=library_contract.restrictions(key,record['limit'])
        if key in gallery_ids:record['gallery']=figure_library.card_link(key)
        selection50.publish(group,record,registry)
        save('shelf/item/'+key+'.json',record)
    save('shelf/cards.json',directory)
    labels=dict(core['groups'])
    labels.update({'original-'+t['file'].split('/')[-1][:-5]:t['topic'] for t in load('index.json')['topics']})
    subjects={}
    for group,rows in groups.items():
        # Short, individually addressable pages, with an index of ID ranges.
        rows.sort()
        pages=[]
        for start in range(0,len(rows),20):
            batch=rows[start:start+20]
            path=f'shelf/groups/{group}-{start//20+1}.txt'
            content='\n'.join(' ｜ '.join(r) for r in batch)
            Path(path).write_text(labels[group]+' · '+POLICY+'\n'+content+'\n')
            pages.append(batch[0][0]+' 至 '+batch[-1][0]+' '+SITE+path)
        path='shelf/groups/'+group+'.txt'
        Path(path).write_text(labels[group]+' · 依資料編號排序\n'+'\n'.join(pages)+'\n')
        subjects[group]=dict(title=labels[group],count=len(rows),url=SITE+path)
    counts=dict(cards=len(cards),outlines=len(outlines),static_stat_topics=len(static),additional_figures=len(stock)+2+sum(1 for d in ("farm42","nature42","boundary42") for f in Path(d).glob("*-bw.svg")),
                core_plots=sum(len(c.get('charts',{})) for c in cards.values() if 'group' in c),
                charts=sum(map(len,charts.values())),studio=len(maps),stats=len(stats),quality=quality['counts'])
    save('shelf/index.json',dict(policy=POLICY,caution=CAUTION,start=ROOT+'start.txt',counts=counts,
         note='各製圖工具設定重疊，不能相加為成圖數。空白圖及專題圖分列。',cards=ROOT+'cards.json',
         quick=SITE+'quick/index.json',selection=SITE+'quick/start.txt',transects=SITE+'nature46/index.json',direct=ROOT+'routes.txt',alternatives=ROOT+'alternatives.json',ready=dict(farm=SITE+'farm42/index.json',nature=SITE+'nature42/index.html',regions=SITE+'boundary42/index.json',tropic=[SITE+'stock41/tropic.svg',SITE+'stock41/tropic-bw.svg'],editions=SITE+'stock41/index.json',plates=SITE+'stock41/plates.json',outlines=SITE+'outlines/index.json',statistical=static),
         settings=dict(studio=SITE+'studio/maps.json',statistics=SITE+'api/stat-all.json',charts=SITE+'api/charts.json',core=SITE+'core/index.json'),
         sources=SITE+'official/sources.json',quality=SITE+'guide/quality.json',topics=SITE+'guide/topics.json',groups=subjects))
    text=f"""GeoTeachAI｜找圖、找資料、查證。先核對範圍、期間、指標、單位與分母。優先交付吻合的現成圖，再選有查核紀錄的製圖設定或組合圖層。無數值請回原站，缺漏或版本不符就停止推論。
全庫選圖與原值 {SITE}quick/start.txt
缺資料或範圍不合時，先說明差異，不可冒充原題。替代圖與使用限制 {ROOT}alternatives.txt
直接取圖，縣市、世界指標、底圖、氣候與作物 {ROOT}routes.txt
農業、氣候、世界統計按主題查原值及製圖 {SITE}quick/index.json
現成圖表（彩色、黑白、原站與調整設定） {SITE}stock41/index.html
世界人口密度 2024 年 {cards['WB-EN.POP.DNST']['charts']['2024']}
全球板塊界線與地震震央 {SITE}stock41/plates.svg 核對範圍 {SITE}stock41/plates.json
現成空白圖、國家、鄉鎮 {SITE}outlines/start.txt
臺中市 2025 年底高齡占比 {SITE}C49.svg 原表核對與黑白版 {ROOT}item/C49.json
臺灣 2018–2025 年各縣市的鄉鎮出生、死亡、遷移、年底人口與高齡占比 {SITE}explore/towns.html
各縣市製圖速查 {ROOT}towns.txt\n請開該年度縣市頁，使用表格上方當地連結，不要交付全臺圖。
2018–2025 出生與死亡逐月原表核對，依年份更換檔名 {SITE}guide/registrations-2025.json
例如臺南市 {SITE}explore/2025-臺南市.html
出生登記 {cards['TWA2025']['charts']['births']}&county=臺南市
巴西 2022 年普查人口前五州（現成統計圖，完整表需連線） {ROOT}item/R3901.json
世界各國高齡占比 {ROOT}item/C02.json
臺灣測站常年氣溫、溼度、風速 {ROOT}item/C60.json
自選範圍、等高距與疊圖 {SITE}outlines/compose.txt
課綱、黑白及練習圖 {SITE}gallery/start.txt
地理分析通則與選用建議 {SITE}quick/principles.txt
依教學問題查數值 {SITE}explore/ 主題與圖層 {SITE}guide/topics.html
依編號讀單卡，例 {ROOT}item/TWA2025.json
先讀 read 和 sources，再看 quality.proof 的範圍與日期。ready 為現成圖，settings 是瀏覽器 Python 設定，勿聲稱已執行。recommend 為可選建議，勿自行加圖層。
{CAUTION}
完整索引 {ROOT}index.json 全卡 {ROOT}cards.json
"""
    Path('shelf/start.txt').write_text(text+SHORT+'\n'+''.join(f"{s['title']} {s['count']} {s['url']}\n" for s in subjects.values()))
    page=Path('shelf.part').read_text().replace('@OUTLINES@',str(counts['outlines'])).replace('@CARDS@',f"{len(cards):,}")
    Path('shelf/index.html').write_text(page)
    import find43
    find43.publish(cards, counties, outlines, stock)


if __name__=='__main__':
    publish()
