"""Small script-free paths to existing tables. Copy only registered chart URLs."""
from source_policy import POLICY
import csv
import wdi47
import catalog47
from collections import defaultdict
from decimal import Decimal
from html import escape as esc
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from teaching_guide import SITE, load, save
from routes41 import WORLD
from find43 import link, section

BASE = SITE+'quick/'
OUT = Path('quick')
FIND = SITE+'shelf/find.html'
COMMON = {
    **WORLD, 'AG.LND.PRCP.MM':'長期平均年降水深度（非單年實測）', 'SP.POP.TOTL':'總人口數','SM.POP.NETM':'淨遷移人數','FP.CPI.TOTL':'消費者物價指數', 'NY.GDP.PCAP.KD':'人均 GDP（2015 年不變美元）',
    'NY.GDP.MKTP.KD.ZG':'實質 GDP 年成長率','SL.UEM.TOTL.ZS':'失業率（國際勞工組織模型估計）',
    'AG.LND.AGRI.ZS':'農業用地占土地面積比率','AG.YLD.CREL.KG':'穀物單位面積產量',
    'EG.ELC.ACCS.ZS':'可使用電力的人口比例','EG.FEC.RNEW.ZS':'再生能源占最終能源消費比率',
    'NV.AGR.TOTL.ZS':'農林漁業附加價值占 GDP 比率','FP.CPI.TOTL.ZG':'消費者物價年增率',
    'NE.EXP.GNFS.ZS':'商品與服務出口占 GDP 比率','SI.POV.GINI':'吉尼指數',
    'AG.PRD.FOOD.XD':'糧食生產指數','AG.LND.CROP.ZS':'永久作物用地占土地面積比率',
}

def page(name,title,note,body,parent='index'):
    nav=link(FIND,'圖表速查')
    if name!=parent:
        nav+='　/　'+link(BASE+parent+'.html','回主題')
    (OUT/(name+'.html')).write_text(f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}｜GeoTeachAI</title><link rel="stylesheet" href="../shelf/find.css">
<main><nav>{nav}</nav><h1>{esc(title)}</h1><p>{esc(note)}</p>
{''.join(body)}
<footer>{link(BASE+'index.json','分層 JSON 目錄')}　{link(SITE,'GeoTeachAI')}</footer></main></html>''',encoding='utf-8')
    return BASE+name+'.html'

def info(key):
    return load('shelf/item/'+key+'.json')

def table(card):
    with Path(card['csv'].removeprefix(SITE)).open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==card['rows'] and all(x['資料卡']==card['id'] for x in rows)
    return rows

def proof(c):
    p=c['quality']['proof']
    return p['date']+' 核對範圍｜'+p['scope'] if p else c['quality']['label']

def refs(c):
    return [link(c['csv'],'下載 CSV'), link(SITE+'digest/'+c['id']+'.html','全部原值'),
            link(SITE+'shelf/item/'+c['id']+'.json','查證紀錄與設定')]

def summary(rows,column):
    values=[Decimal(r[column]) for r in rows]
    assert values and all(v.is_finite() and v>=0 for v in values)
    top=max(values)
    return '、'.join(r['行政區'] for r,v in zip(rows,values) if v==top)+' '+format(top,',f')+' '+column.split('_')[1]

def farm(keys,stock):
    items=[]
    for key in sorted(keys):
        card=info(key)
        rows=table(card)
        title=card['title']
        assert len(set(r['行政區代碼'] for r in rows))==len(rows)
        by_area=defaultdict(list)
        body=[]
        for r in rows:
            by_area[r['行政區'][:3]].append(r)
        for chart in card['settings']['charts']:
            url=chart['url']
            query=parse_qs(urlsplit(url).query)
            assert query['id']==[key] and query['scale']==['town' if key.endswith('T') else 'county']
            metric=query['metric'][0]
            col,=[col for col in rows[0] if col.startswith(metric+'_')]
            body.append(section(metric+'最高｜'+summary(rows,col),
                        [link(url,'畫'+metric+'比例符號圖'),*stock.get(url,[])]))
        body.append(section('農糧署｜'+proof(card),[link(card['sources'][0],'農情報告資源網'),*refs(card)]))
        cols=list(rows[0])[2:4]
        if key.endswith('T'):
            body.append('<h2>各縣市內表列最高鄉鎮市區</h2>')
            for area,group in sorted(by_area.items()):
                body.append('<article><strong>'+esc(area)+' · '+str(len(group))+' 區</strong><p>'+
                    '<br>'.join(esc(col.split('_')[0]+'｜'+summary(group,col)) for col in cols)+'</p></article>')
        else:
            body.append('<article><strong>各縣市原值</strong><p>'+ '<br>'.join(esc(r['行政區']+'　'+
                        '　'.join(r[col]+' '+col.split('_')[1] for col in cols)) for r in rows)+'</p></article>')
        url=page(key,title,card['period']+'，只比較表列的 '+str(len(rows))+' 筆。'+('鄉鎮圖涵蓋全臺表列地區。' if key.endswith('T') else '')+card['limit'],body,'farm')
        items.append(dict(id=key,title=title,url=url,settings=SITE+'shelf/item/'+key+'.json',menu=BASE+'draw/'+key+'.json'))
    page('farm','臺灣農作物｜縣市與鄉鎮','2025 年全年作。選作物和尺度，看種植面積、收量及表列最高地區。無資料不補零。',[
        section(name,[link(d['url'],d['title'].split('｜')[0].removeprefix('2025 ')) for d in items if d['id'].endswith(suffix)])
        for name,suffix in [('縣市','C'),('鄉鎮市區','T')]])
    return items

def climate(keys,stock):
    items=[]
    for key in sorted(keys):
        c=info(key)
        rows=table(c)
        body=[]
        names=[]
        for chart in c['settings']['charts']:
            url=chart['url']
            name=parse_qs(urlsplit(url).query)['place'][0]
            names.append(name)
            group=sorted((r for r in rows if r['樣點']==name),key=lambda r:int(r['月']))
            assert [int(r['月']) for r in group]==list(range(1,13))
            coords={(Decimal(r['查詢經度']),Decimal(r['查詢緯度'])) for r in group}
            (x,y),=coords
            src,=[u for u in c['sources'] if all(Decimal(parse_qs(urlsplit(u).query)[k][0])==v
                      for k,v in [('longitude',x),('latitude',y)])]
            body.append(section(f'{name}｜經度 {x}、緯度 {y}',[link(url,'畫'+name+'氣候圖'),link(src,'NASA 原值'),*stock.get(url,[])]))
            body.append('<table><caption>'+esc(name)+' · 2001–2025 年</caption><thead><tr><th>月份</th><th>均溫 °C</th><th>降水 mm／日</th></tr></thead><tbody>'+
                ''.join('<tr><th>'+r['月']+'</th><td>'+esc(r['二公尺均溫攝氏'])+'</td><td>'+esc(r['平均每日降水毫米'])+'</td></tr>' for r in group)+'</tbody></table>')
        assert len(set(names))==2 and len(rows)==24
        title='、'.join(names)+'｜'+c['title']
        body.append(section(proof(c),refs(c)))
        path=page(key,title,'NASA POWER 2001–2025 年。'+c['limit']+' 氣候圖將每日量乘以該月份的平均日數，換算估計月總量（2 月按 28.24 天）。NASA 查詢網址未固定期間，核對回傳的起訖年再比較。',body,'cities')
        items.append(dict(id=key,title=title,url=path,settings=SITE+'shelf/item/'+key+'.json',menu=BASE+'draw/'+key+'.json'))
    groups={
        '臺灣與東亞':[36,1,2,3,4,35],
        '東南亞、南亞、中亞與西亞':[5,6,7,8,9,48,49,50,51,10],
        '非洲':[*range(11,16),*range(37,43)],
        '歐洲與俄羅斯':[16,17,18,19],
        '北美洲、中美洲與加勒比海':[20,21,22,23,43,44],
        '南美洲':[24,25,26,45,46,47],
        '大洋洲與太平洋':[27,28,29,30,52,53,54,55,56],
        '極地與跨區域比較':[31,32,33,34],
    }
    lookup={r['id']:r for r in items}
    assert sorted(f'CL{i:02d}' for group in groups.values() for i in group)==sorted(lookup)
    parts=[]
    for name,group in groups.items():
        entries=[lookup[f'CL{i:02d}'] for i in group]
        parts.append(section(name,[link(d['url'],d['title'].split('｜')[0]) for d in entries]))
    page('cities','城市氣候圖','選一組地點查逐月原值或畫單點氣候圖。同名樣點請核對經緯度。',parts)
    return items

def world(keys):
    geo={r[0] for r in load('geo/world.json')}
    by_topic=defaultdict(list)
    methods=defaultdict(list)
    common=[]
    for key in sorted(keys):
        d=load('library/data/world/'+key+'.json')
        c=info(key)
        assert d['id']==key and d['source'] in c['sources']
        plots=c['settings']['plots']
        menu=load('quick/draw/'+key+'.json')
        routes=menu['routes']
        kind=menu['kind']
        assert set(plots)<=set(d['fields'][1:])
        names={r[0] for r in d['rows']}
        assert len(names)==len(d['rows'])
        number=[]
        for i,year in enumerate(d['fields'][1:],1):
            values={r[0]:Decimal(str(r[i])) for r in d['rows'] if r[i] is not None}
            assert all(v.is_finite() for v in values.values())
            matched=len(geo.intersection(values))
            label=f'{year}｜{len(values)} 個有值'
            if year in plots:
                assert matched>=30 and parse_qs(urlsplit(plots[year]).query)=={'id':[key],'plot':[year]}
                label+='，'+str(matched)+' 個可配對底圖'
            route=routes.get(year) or routes.get(kind+'.'+year)
            if route and kind in ('amount','relative','rain'):
                label+='，'+str(matched)+' 個可配對底圖'
            option=link(route,('長期平均' if kind=='rain' else year+' 年')+' · '+menu['chart']) if route else '原表'
            number.append(section(label,[option]))
        alias=COMMON.get(d['code'])
        title=d['title'].split('｜',1)[-1]
        z=wdi47.LABELS[key]
        if z['en']!=title:
            raise ValueError('指標原名有異動，需重核譯名 '+key)
        note='世界銀行 WDI · '+d['code']+'。'+z.get('note','')+proof(c).rstrip('。')+'。僅計本表有值的經濟體。'
        if plots or kind in ('relative','rain'):
            note+='灰色區域表示缺值或無法配對。跨年請用同一組地區和級距，勿直接比顏色。'
        body=[section('先核對指標與單位',[link(d['source'],'世界銀行原站'),*refs(c)])]
        body.append('<p lang="en">'+esc(title)+'</p><p>相關詞｜'+esc(z['keywords'])+'</p>')
        if not plots:
            review=c['chart_review']
            methods[review['chart']].append(key)
        action=link(menu['default_url'],'畫'+menu['chart']+' · '+menu['labels'].get(menu['default'],menu['default'])) if menu['default_url'] else '暫不推薦製圖，請查原表'
        body.append('<article><h2>'+action+'</h2><p>'+esc(menu['limit'])+'</p>'+link(menu['menu'],'製圖選項 JSON')+'</article>')
        if kind in ('base','local') and routes:
            body.append('<details><summary>選其他經濟體</summary>'+' · '.join(link(u,menu['labels'][s]) for s,u in routes.items())+'</details>')
        if 'comparison' in menu:
            body.append(section('第二來源 · '+menu['comparison']['lineage'],[link(menu['comparison']['source'],'限定範圍比對紀錄 · '+key)]))
        if 'anomaly' in menu:
            body.append(link(menu['anomaly'],'負發電量查核紀錄'))
        proof_record=c['quality']['proof']
        if proof_record:
            body.append('<details><summary>查看原表核對方式</summary><p>比對指標、經濟體代碼、年份、數值與空白位置。原表檔案日期 '+
                        esc(proof_record['member_date'])+'。僅涵蓋本站摘錄，同源核對。</p>'+
                        link(proof_record['original'],'世界銀行整批原表（大型 ZIP）')+' · '+link(proof_record['source'],'核對紀錄 JSON')+'</details>')
        path=page(key,z["zh"],note,body+number,'world')
        if alias:
            common.append(link(path,alias))
        by_topic[d['topic']].append(dict(id=key,title=title,title_zh=z["zh"],keywords=z["keywords"],url=path,settings=SITE+'shelf/item/'+key+'.json',maps=len(routes) if kind in ('legacy','relative','amount','rain') else 0,chart=menu['chart'],menu=menu['menu'],default_url=menu['default_url']))
    topics=[]
    links=[]
    for idx,(topic,items) in enumerate(sorted(by_topic.items())):
        slug='w'+str(idx)
        save(OUT/(slug+'.json'),items)
        batches=[]
        parts=[]
        for n in range(0,len(items),16):
            batch=items[n:n+16]
            label=batch[0]['title_zh'].split('（')[0]+' 等｜'+batch[0]['id'][3:]+' 至 '+batch[-1]['id'][3:]
            pageurl=page(slug+'-'+str(n),topic+'｜'+label,'點選指標查英文原名、原始來源、可用年份與製圖設定。',[
                section(item['id'][3:]+' · '+item['chart'],
                       [link(item['url'],item['title_zh'])]) for item in batch],slug)
            part=slug+'-'+str(n)+'.json'
            save(OUT/part,batch)
            parts.append(dict(label=label,mini=catalog47.mini(slug+'-'+str(n),batch),index=BASE+part,count=len(batch)))
            batches.append(link(pageurl,label))
        save(OUT/(slug+'-parts.json'),parts)
        url=page(slug,topic,'依世界銀行指標代碼排序。',[section('選取指標範圍',batches),link(BASE+slug+'.json','全部指標 JSON')],'world')
        topics.append(dict(topic=topic,count=len(items),url=url,parts=BASE+slug+"-parts.json",index=BASE+slug+'.json'))
        links.append(link(url,topic+' · '+str(len(items))))
    terms=defaultdict(list)
    for key,z in wdi47.LABELS.items():
        for word in z['keywords'].split():
            terms[word].append(key)
    save(OUT/'terms.json',dict(guide='相關詞不代表同義詞。依資料卡代碼開啟 '+BASE+'{id}.html，先查英文原名、單位與適用年份。',terms=terms))
    method_links=[]
    for n,(method,keys) in enumerate(sorted(methods.items())):
        parts=[]
        for i in range(0,len(keys),24):
            batch=keys[i:i+24]
            url=page(f'method-{n}-{i}',method+' · '+str(i+1)+'–'+str(i+len(batch)),
                     '點選指標確認適用範圍、原表及可用的製圖選項。',
                     [section('選擇指標',[link(BASE+k+'.html',wdi47.LABELS[k]['zh']) for k in batch])],'methods')
            parts.append(link(url,str(i+1)+'–'+str(i+len(batch))+' · '+batch[0][3:]+' 至 '+batch[-1][3:]))
        method_links.append(section(method+' · '+str(len(keys)),parts))
    page('methods','按圖表找指標','總量用分級符號，比例看分布，淨額保留正負，本幣只看同一地區。下列為新增圖表與暫緩項目，原有分層設色圖請回世界統計查詢。',method_links,'world')
    save(OUT/'methods.json',dict(guide='讀 '+BASE+'draw/{id}.json，確認查證範圍、圖表與限制。只給 routes 內符合指定年份或經濟體的完整網址。沒有對應設定就回報缺口，勿用預設圖替代。',methods=methods))
    words=['少子化','人口老化','人口密度','都市化','貧富差距','人均GDP','糧食安全','森林覆蓋率','降雨量']
    page('world','世界統計｜選指標與年份','指標頁提供來源、單位與可選圖表，亦可用資料表另行分析。缺值不代表零。',[
        section('找指標',[link(SITE+'directory.html?topic=core-world','用中文、英文或代碼搜尋'),link(BASE+'methods.html','按圖表找指標'),link(BASE+'zh.json','中英對照 JSON')]),
        section('教學關鍵字',[link(SITE+'directory.html?topic=core-world&q='+word,word) for word in words]),
        '<p>中文為本站教學譯名。相關詞供搜尋，請以指標定義及單位判讀。</p>',section('常用指標',common),section('全部主題｜按指標代碼查',links)])
    return topics

def publish():
    OUT.mkdir(exist_ok=True)
    stock={}
    for fig in load('stock41/index.json'):
        stock[fig['url']]=[link(fig['svg'],'彩色圖'),link(fig['bw'],'黑白圖')]
    cards=load('shelf/cards.json')
    if set(wdi47.LABELS)!={k for k in cards if k.startswith('WB-')}:
        raise ValueError('請核對世界指標與中英對照表')
    save(OUT/'zh.json',wdi47.LABELS)
    result={}
    for prefix,slug,fn in [('CL','cities',climate),('FARM','farm',farm),('WB-','world',world)]:
        keys=[key for key in cards if key.startswith(prefix)]
        data=fn(keys) if fn is world else fn(keys,stock)
        save(OUT/(slug+'.json'),data)
        result[slug]=dict(index=BASE+slug+'.json',html=BASE+slug+'.html',count=sum(d.get('count',1) for d in data))
    catalog47.publish(cards,page)
    import selection50
    selection50.start()
    result['catalog']=dict(index=BASE+'catalog.json',html=BASE+'catalog.html',count=len(cards))
    save(OUT/'index.json',dict(start=BASE+'start.txt',external_source_policy=POLICY,guide='全庫每卡都有 menu。先讀查證範圍與限制，依 labels 選同鍵 routes 的完整網址。過長改讀 parts，查無指定條件勿替代。分頁先讀 mini 精簡清單。catalog 涵蓋全庫，其他入口為重疊的專題速查。按 group 選分頁，讀原值、查證狀態與設定。依主題讀 index，世界統計再選 topic，清單過長改讀 parts 後選分頁 index。開 url 讀原值及圖表連結。世界指標另讀 menu 的 limit 與 routes，依年或經濟體選原網址。或讀 settings 的 sources、quality、csv 與 settings.plots 或 charts。選中相符的參數原樣交付，查無同年同尺度地圖需明說。',subjects=result,world_terms=BASE+'terms.json',world_methods=BASE+'methods.json',world_audit=SITE+'guide/wdi48.json'))
    page('index','查數值與製圖','從原表查證，再選適合的地圖或圖表。',[section('依主題查詢',[
        link(BASE+'catalog.html','跨主題速查'),link(BASE+'farm.html','臺灣農業'),link(BASE+'cities.html','城市氣候'),link(BASE+'world.html','世界統計')])])

if __name__=='__main__':
    publish()
