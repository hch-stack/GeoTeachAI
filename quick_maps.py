"""One static hop from the homepage to source, values and approved Python links."""
from collections import defaultdict
from html import escape as e
from pathlib import Path
from map_finder import base, read, AREAS, REGIONS, TW_FIELDS, TERRAIN

ROOT = Path('maps')
START = base+'maps/'
RULE = ('製圖請直接提供下列符合年份、地區、指標與圖種的完整網址。指定疊圖時，把 stats.html?map= 改為 studio.html?map=，保留圖號並加 &amp;layers=rivers,latitude,cities，只留指定且支援的河川、緯線、城市。全臺可另加臺鐵車站 rail、補充河段 streams、城鎮 places，不用 cities，單縣市請查可用圖層，等值線不疊圖。'
        '只讀到本站表格請標示「本站整理值」；未讀到資料列不報數字，未開原站不稱已查證。'
        '缺值不當零，點子位置僅供示意。')


def link(url, label=None):
    return f'<a href="{e(url)}">{e(label or url)}</a>'


def write(slug, title, body):
    text = f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}｜GeoTeachAI</title>
<style>body{{margin:2em auto;padding:0 5%;max-width:58rem;font:1rem/1.6 system-ui;color:#214638;overflow-wrap:anywhere}}
a{{color:#13634c;text-underline-offset:.2em}}h1{{font-size:1.45rem}}h2{{font-size:1.15rem}}
pre{{white-space:pre-wrap;background:#f4f8f4;padding:1rem;line-height:1.8}}p{{margin:.8em 0}}
details{{margin:1em 0}}summary{{font-weight:bold;cursor:pointer}}</style>
<nav>{link(base,'GeoTeachAI 首頁')} · {link(START,'查其他地圖')}</nav>
<main><h1>{e(title)}</h1>{body}</main></html>'''
    (ROOT/(slug+'.html')).write_text(text)


def page(slug, title, sources, maps, fields, rows, notes):
    body = '<p>原始來源 '+ ' · '.join(link(u) for u in sources)+'</p>'
    body += '<p>'+RULE+'</p>'
    for label,url in maps:
        body += f'<p><b>{e(label)}</b><br>\n{link(url)}\n</p>'
    if rows:
        body += '<h2>本站整理值 · '+str(len(rows))+' 筆</h2>'
        body += '<pre>'+e('\n'.join('|'.join(map(str,row)) for row in [fields,*rows]))+'</pre>'
    body += '<h2>資料說明與使用限制</h2>'+''.join('<p>'+e(s)+'</p>' for s in notes if s)
    write(slug,title,body)
    return START+slug+'.html'


def publish():
    ROOT.mkdir(exist_ok=True)
    stats = read('api/stat-all.json')
    kinds = read('api/stat-maps.json')['kinds']
    groups = defaultdict(list)
    for key,r in stats.items():
        slug = r['id']
        if slug=='C08' and r['area'] not in AREAS:
            slug += '-'+r['area']
        groups[slug].append((key,r))
    sections = defaultdict(list)
    ages = '臺灣年底戶籍人口｜全臺鄉鎮市區，含幼年人口、青壯年、高齡人口、總人口與扶養比'
    for batch in read('core/index.json')['batches']:
        if batch['group']!='ages':continue
        for card in read(batch['url'].removeprefix(base)):
            k = card['id']
            fields = ['population','age0_14','age15_64','age65','senior_pct','dependency_ratio']
            values = read(card['json'].removeprefix(base))
            assert all(row['period']==card['period'] for row in values)
            url = page(k,card['title'],[card['source']],
                       [(TW_FIELDS[f],card['charts'][f]) for f in fields],
                       ['行政區','總人口','0–14歲','15–64歲','65歲以上','高齡占比%','扶養比'],
                       [[r['name'],*(r[f] for f in fields)] for r in values],
                       [card['limit'],card['license'],card['credit']])
            sections[ages].append(link(url,card['period']))
    for slug,items in groups.items():
        key,first = items[0]
        k = first['id']
        area = first['area']
        maps = []
        if k=='ETOPO':
            for _,r in items:
                w,s,east,n = r['box']
                maps.append((r['title']+f'｜西界 {w}°、東界 {east}°、南界 {s}°、北界 {n}°｜'+r['credit'],r['url']))
            url = page(k,'ETOPO 2022 地形等值線圖',read('spatial/atlas.json')['relief']['source'],
                       maps,[],[],['列出的是製圖範圍，請勿套用山峰點位圖的範圍。'])
            sections['地形等值線圖'].append(link(url,'、'.join(t[0] for t in TERRAIN.values())))
            continue
        if k=='G-WB5104':
            d=dict(title='各國長期平均年降水量（資料欄年份）',unit='毫米／年',
                   rows=read('api/G-WB5104.json'),fields=['經濟體','代碼','資料欄年份','長期平均'],
                   source=read('api/cards.json')[k]['links'],limit=first['limit'],
                   credit=first['credit'],terms='https://data.worldbank.org/summary-terms-of-use')
        else:
            d = read('api/tables/'+k+'.json')
        rows = d['rows']
        years = '、'.join(sorted({r['year'] for _,r in items}))
        title = d['title']+' · '+years+' · '+d['unit']
        for _,r in items:
            maps.append((AREAS.get(r['area'],r['area'])+' '+kinds[r['kind']]+' '+r['title'],r['url']))
        if area=='world':
            section = '世界各國與各洲分層設色圖'
            assert all(row[2]==years for row in rows)
            label = d['title']+' '+k+'-'+years
            assert all(code==k+'-'+years+'-value-shade-'+v['area'] for code,v in items)
            maps = [(AREAS[r['area']]+' 分層設色圖',r['url']) for _,r in items]
            if len(items)!=7:
                label+='（僅限'+ '、'.join(AREAS[r['area']] for _,r in items)+'）'
        elif slug.startswith('C08-'):
            section = '2025 單一縣市各鄉鎮市區｜總人口、65 歲以上人數與占比，分級符號圖、點子圖及分層設色圖'
            rows = [r for r in rows if r[0].startswith(area)]
            assert rows
            title = area+'｜'+title
            label = area
        elif k.startswith('FARM'):
            section = '臺灣農業｜種植面積及產量，分級符號圖與點子圖'
            label = d['title'].split('｜')[0]+' '+AREAS[area]
        else:
            section = '臺灣人口與密度'
            label = years+' '+('臺灣縣市與全臺鄉鎮' if k=='C08' else '')+d['title']
        url = page(slug,title,d['source'],maps,d['fields'],rows,[d['limit'],d['credit'],d['terms']])
        sections[section].append(link(url,label))
    body = '<p>選指標可同頁讀數值、原始來源及 Python 製圖網址。'+RULE+'</p>'
    for section,links in sections.items():
        body += '<p><b>'+section+'</b><br>'
        if section==ages:
            body += '全臺地圖 '+base+'core.html?id=AGE年份&amp;plot=欄位，幼年 age0_14、青壯年 age15_64、高齡 age65、高齡占比 senior_pct、總人口 population、扶養比 dependency_ratio。<br>'
        if section.startswith('世界'):
            body += ('分層設色圖網址為 '+base+'stats.html?map=代碼-年份-value-shade-範圍。各項已列代碼-年份，範圍用 '+
                     '、'.join(v+'='+k for k,v in dict(world='全球',**REGIONS).items())+'。只可用所列範圍。<br>')
        body += ' · '.join(links)+'</p>\n'
    write('index','按地區與指標找數值和地圖',body)
    return '<details class="fastmaps"><summary>依指標直接查數值與地圖</summary>'+body+'</details>'
