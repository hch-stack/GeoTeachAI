"""Publish a static, allowlist-based map index. One source card can have many map settings."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

SITE = 'https://hch-stack.github.io/GeoTeachAI/'
ROOT = SITE+'studio/'
OUT = Path('studio')
METHODS = {'shade':'分層設色圖，依當前範圍取分位數','symbol':'分級符號圖，行政區代表點',
           'dot':'點子圖，區內隨機示意','contour':'等值線圖，0.25° 格網內插'}
STATUS = {'source':'來源線索，須另行取值查證','csv':'可下載試算，工坊未配對底圖',
          'live':'須連線取值，工坊未配對底圖','map':'工坊可直接製圖'}
RULES = ('只使用列出的製圖網址，依年份、地區、單位及指標核對。缺值不可補零，不能以相近指標取代。'
         '可在網址後加 &layers= 及該圖支援的英文圖層代碼，以半形逗號分隔。'
         'rivers 選錄河段、latitude 選錄緯線（臺灣僅北緯 23.5°）、cities 選錄城市（僅供定位，非城市統計）。全臺另有 places 選錄城鎮、rail 臺鐵車站（未列觀測日，不含路線）、streams 補充河段（非完整河網）、weather 氣象署測站（位置，不含觀測值）。不加圖層時省略整個 layers 參數。')
STYLE = '''body{font:17px/1.75 system-ui,sans-serif;color:#203b34;background:#faf9f4;margin:auto;max-width:50rem;padding:1rem 5%;overflow-wrap:anywhere}a{color:#095c49;text-underline-offset:.2em}nav{padding:.7em 0}h1{font-size:1.7em;line-height:1.4}h2{font-size:1.2em}section{padding:.75em 1em;border-radius:1em;background:white;margin:1em 0}li{margin:.6em 0}small{display:block;color:#465850}'''

def read(path):
    return json.loads(Path(path+'.json').read_text())

def link(url, label):
    return '<a href="'+escape(url)+'">'+escape(label)+'</a>'

def page(name, title, body):
    nav=link(SITE+'studio.html','地理製圖工坊')+'　·　'+link(ROOT,'製圖速查')+'　·　'+link(SITE,'首頁')
    (OUT/name).write_text('<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+
        '｜GeoTeachAI</title><style>'+STYLE+'</style><nav>'+nav+'</nav><h1>'+escape(title)+'</h1>'+body+'</html>\n')

def dump(name,rows):
    (OUT/name).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')

LOCAL=read('local-layers')['areas']

def layers(r):
    if r.get('county'):
        covered={k for n,v in LOCAL.items() if n.startswith(r['county']) for k in v}
        return [k for k in ['rivers','latitude','rail','streams','places','weather'] if k in covered]
    if r['kind']=='contour':
        return []
    if r.get('geo')=='world':
        return ['rivers','latitude','cities']
    if r.get('geo') in ('town','county'):
        return ['rivers','latitude','rail','streams','places','weather']
    raise ValueError(r)

def extend(cards, themes, maps, groups):
    import studio_surface,studio_market,studio_points, studio_local, studio_regions, studio_audit
    extra={}
    themes['twlocal']='臺灣縣市專題 · 刑案、所得及人口'
    themes['grid']='地形與土地覆蓋格網'
    for engine,module in [('surface',studio_surface),('market',studio_market),('points',studio_points),('local',studio_local),('regions',studio_regions)]:
        for key,rows in module.configurations().items():
            assert key not in groups
            supplement=key not in cards
            if supplement:
                c=rows[0]
                cards[key]=dict(title=c.get('label',c['title']),links=[c['source']],url=c['source'],
                                period=c['year'],limit=c['limit'],browse='grid' if engine=='surface' else 'twlocal')
            card=cards[key]
            extra[key]=rows
            for i,r in enumerate(rows,1):
                slug=f'{key}-{i}'
                geo=r.get('geo','world')
                path=('studio-tw/' if supplement else 'api/')+key+'.json'
                path=r.get('dataPath',path)
                r.update(id=key,engine=engine,slug=slug,geo=geo,label=card['title'],
                         dataPath=path,url=SITE+'studio.html?map='+slug)
                r.setdefault('source',card['url'])
                r.setdefault('metric',r['title'])
                method={'terrain':'地形分層設色圖','cover':'土地覆蓋類別圖','shade':'分層設色圖，限本圖分級','proportional':'比例符號圖，圓面積表示總量',
                        'point':'位置圖，僅標示樣點','extent':'範圍圖，非實際邊界','route':'剖面路線圖，非交通線'}[r['kind']]
                row={k:r[k] for k in ('id','year','title','unit','area','layers','url','limit')}
                row.update(method=method,card=card['url'],sources=card['links'],data=SITE+path,
                           boundary=SITE+'geo/'+geo+'.json' if geo else None,
                           overlay=SITE+('overlay-world.json' if geo=='world' else 'overlay-tw.json') if r['layers'] else None)
                groups[key].append(row)
                maps[slug]=row
    dump('extra.json',extra)
    studio_audit.publish()

def publish():
    OUT.mkdir(exist_ok=True)
    cards, stats = read('api/cards'), read('api/stat-all')
    areas=read('api/stat-maps')['areas']
    themes={Path(t['file']).stem:t['topic'] for t in read('index')['topics']}
    assert set(themes)=={d['browse'] for d in cards.values()}
    maps, groups, catalog = {}, defaultdict(list), {}
    relief = read('spatial/atlas')['relief']
    for slug,r in stats.items():
        key=r['id']
        assert r['url']==SITE+'stats.html?map='+quote(slug)
        if key not in ('ETOPO','G-WB5104'):
            period=cards[key]['period']
            assert cards[key]['access']=='csv' and (r['year'] in period or
                (key=='C42' and period=='2018–2020' and r['year']=='2019')), key
        area=areas.get(r['area']) or (r['county']+'各鄉鎮市區' if r.get('county') else r['title'].split('｜')[0])
        if r.get('geo')=='world':
            area+='各經濟體'
        row=dict(id=key,year=r['year'],title=r['title'],unit=r['unit'],area=area,
                 method=METHODS[r['kind']],layers=layers(r),url=SITE+'studio.html?map='+quote(slug),
                 card=r['source'],sources=cards[key]['links'] if key!='ETOPO' else relief['source'])
        row['data']=SITE+('api/'+key+'.json' if r.get('geo') else 'spatial/relief.json')
        row['boundary']=SITE+'geo/'+r['geo']+'.json' if r.get('geo') else None
        row['overlay']=SITE+('overlay-world.json' if r.get('geo')=='world' else 'overlay-tw.json') if row['layers'] else None
        row['limit']=r.get('limit') or (cards[key].get('limit','') if key!='ETOPO' else relief['credit'])
        groups[key].append(row)
        maps[slug]=row
    extend(cards,themes,maps,groups)
    dump('maps.json',maps)
    summary=[]
    for key,rows in groups.items():
        name=key+'.html'
        card=cards.get(key)
        title=card['title'] if card else relief['title']
        credit=rows[0]['limit'] if key in ('C45','C46') else card.get('limit','') if card else relief['credit']
        if key=='G-WB5104':
            credit='2022 是資料欄位。長期平均降水深度不代表 2022 單年實測雨量。'+credit
        source=' · '.join(link(u,'原始來源 '+str(i)) for i,u in enumerate(rows[0]['sources'],1))
        header=link(ROOT+'mix-'+key+'.html','選圖層，複製完整網址')+' · '+link(rows[0]['card'],'資料與限制')+' · '+link(rows[0]['data'],'製圖資料 JSON')+' · '+source+'<p>'+escape(credit)+'</p><p>'+escape(RULES)+'</p>'
        if card:
            if card.get('csv'):
                header+=link(card['csv'],'下載 CSV')
            if card.get('ready'):
                header+=' · '+link(card['ready'],'Python 資料包')
        else:
            header+='僅供區域判讀。2022 是版本年，零公尺等值線不能當作精確海岸。'
        for i in range(0,len(rows),16):
            path=key+('-'+str(i//16+1) if i else '')+'.html'
            nav='　'.join(link(ROOT+key+('-'+str(j//16+1) if j else '')+'.html','第 '+str(j//16+1)+' 頁 · '+rows[j]['area']) for j in range(0,len(rows),16)) if len(rows)>16 else ''
            body=''
            for row in rows[i:i+16]:
                body+='<section><b>'+escape(row['area']+' · '+row['year']+' · '+row['title'])+'</b><br>'+escape(row['method']+' · '+row['unit'])+'<br>可加圖層 '+(', '.join(row['layers']) or '無')+'<br>'+link(row['url'],row['url'])+'</section>'
            page(path,key+' · '+title,header+'<p>'+nav+'</p>'+body+nav)
        summary.append('<li>'+link(ROOT+name,key+' · '+title)+'　'+'、'.join(sorted({r['year'] for r in rows}))+'</li>')
    pages=['available'+(f'-{i//50+1}' if i else '')+'.html' for i in range(0,len(summary),50)]
    nav='　'.join(link(ROOT+n,str(i+1)) for i,n in enumerate(pages))
    for i,name in enumerate(pages):
        page(name,'可直接製圖的資料 · 第 '+str(i+1)+' 頁',escape(RULES)+'<p>'+nav+'</p><ul>'+''.join(summary[i*50:i*50+50])+'</ul>'+nav)
    by_theme=defaultdict(list)
    for key,c in cards.items():
        status='map' if key in groups else c['access']
        item=dict(id=key,topic=themes[c['browse']],title=c['title'],period=c.get('period') or ('2022 欄位，長期平均' if key=='G-WB5104' else None),
                  status=status,description=STATUS[status],card=c['url'],sources=c['links'],
                  maps=ROOT+key+'.html' if key in groups else None)
        catalog[key]=item
        by_theme[c['browse']].append(item)
    dump('catalog.json',catalog)
    import studio_gaps
    studio_gaps.publish()
    import studio_routes
    studio_routes.publish(groups,catalog)
    import studio_chinese
    studio_chinese.publish(maps,catalog,stats)
    sections=''
    for key,title in themes.items():
        items=sorted(by_theme[key],key=lambda d:(not d['maps'],d['id']))
        base=ROOT+key+'-'
        nav='　'.join(link(base+str(i//24+1)+'.html',str(i//24+1)) for i in range(0,len(items),24))
        sections+='<li>'+link(base+'1.html',title)+' · '+str(len(items))+' 張　'+nav+'</li>'
        for i in range(0,len(items),24):
            body=''
            for r in items[i:i+24]:
                body+='<li>'+link(r['card'],r['id']+' · '+r['title'])+'<small>'+escape(r['period'] or '年份需另核')+' · '+(link(r['maps'],r['description']) if r['maps'] else r['description'])+' · '+link(r['sources'][0],'來源')+'</small></li>'
            page(key+'-'+str(i//24+1)+'.html',title+' · 第 '+str(i//24+1)+' 頁','分頁　'+nav+'<ul>'+body+'</ul>'+nav)
    examples=''
    asian='G-WB5104-2022-value-shade-asia'
    for slug in ['TWCR2025-1','C45-1',asian if asian in maps else 'C75-2022-value-shade-asia','FARMRICET-2025-area-symbol-town','C08-2025-rate-shade-county']:
        r=maps[slug]
        url=r['url']+'&layers='+','.join(r['layers'])
        examples+='<li>'+escape(r['area']+' · '+r['title']+('，非單年實測' if slug==asian else ''))+'<br>'+link(url,url)+'</li>'
    blank=''
    regions=read('workshop/regions')
    for region,chosen,label in [('sea','coast,rivers,equator','東南亞海岸、河川與赤道'),
                                 ('tw','coast,borders,rivers','臺灣本島海岸、縣市界與河川')]:
        assert set(chosen.split(','))<=set(regions[region]['layers'])
        url=SITE+'blank.html?region='+region+'&mode=blank&layers='+chosen
        blank+='<li>'+label+'<br>'+link(url,url)+'</li>'
    page('index.html','地理製圖速查', '<section>'+link(ROOT+'zh.html','中文製圖網址')+' · '+link(ROOT+'mix.html','依主題和圖層找完整網址')+' · '+link(ROOT+'available.html','依指標找可直接開啟的地圖')+
         '<p>'+link(ROOT+'grid-1.html','地形與土地覆蓋')+' · '+link(ROOT+'gaps.html','其他資料能怎麼用？')+' · '+link(ROOT+'twlocal-1.html','臺灣刑案、所得與人口')+' · '+link(ROOT+'T3903.html','臺鐵車站')+' · '+link(ROOT+'audit.csv','314 張試算卡審查表')+'</p>'+
         '<p>'+escape(RULES)+'</p>各圖以列出的支援圖層為準。臺灣全臺縣市或鄉鎮圖可加河川、緯線、選錄城鎮及臺鐵車站。單縣市依實際覆蓋範圍列出可用圖層。</section>'
         '<h2>統計地圖組合範例</h2><ul>'+examples+'</ul><h2>純空白地圖</h2>'+
         link(SITE+'workshop/guide.txt','查底圖範圍與專用圖層代碼')+'<ul>'+blank+'</ul><h2>依主題核對資料卡</h2><p>'+
         str(len(catalog))+' 張資料卡（含 21 張工坊專題）中有 '+str(len(groups)-1)+' 張可直接製圖。另有 ETOPO 地形底圖，共 '+str(len(maps))+
         ' 組設定。其他資料請先確認原始來源及適用範圍。</p><ul>'+sections+'</ul>'+
         '<h2>程式讀取</h2>'+link(ROOT+'catalog.json','全部資料卡與製圖狀態 JSON')+' · '+link(ROOT+'maps.json','製圖設定與來源 JSON'))

if __name__=='__main__':
    publish()
