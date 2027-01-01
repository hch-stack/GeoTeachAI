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
    local = slug.startswith('C08-')
    wb = 'https://data.worldbank.org/indicator/'
    if local or slug in ('C08','C49'):
        original = read('official/groups/twlocalpop.json')['2025']
        assert original['source'] in sources and {str(r[1]) for r in rows} == {'2025'}
        body += '<p>'+link(original['download'],'內政部 2025 年 12 月村里原表 CSV')+'。依區域別合計人口數及 65 歲以上各年齡男女，高齡人口占比為高齡人數除以總人口再乘 100%。不足全區筆數請勿排名。</p>'
    elif sources and sources[0].startswith(wb) and fields == ['經濟體','代碼','年份','數值']:
        year, = {str(r[2]) for r in rows}
        indicator = sources[0].removeprefix(wb)
        url = f'https://api.worldbank.org/v2/country/all/indicator/{indicator}?date={year}&format=json&per_page=400'
        body += '<p>'+link(url,'世界銀行 '+year+' 年原始資料 JSON')+'。依三碼及年份核對，排除區域彙總。缺值不可當零或替換年份。只使用下列有資料的範圍。</p>'
    if not local:
        body += '<p>'+RULE+'</p>'
    else:
        body += '<p>未核原表請註明本站整理值。比例用分層設色，人數用分級符號。</p>'
        from fractions import Fraction
        rates = [Fraction(int(r[3]),int(r[2])) for r in rows]
        spread = float(100*(max(rates)-min(rates)))
        def extreme(col, select):
            values = [(r[0][3:], Fraction(int(r[3]),int(r[2])) if col == 0 else int(r[col])) for r in rows]
            v = select(x for _,x in values)
            return '、'.join(name for name,x in values if x==v) + (f'{float(v):.2%}' if col==0 else str(v))
        body += f'<p>全區核對（{len(rows)} 筆），高齡占比相差{spread:.2f}個百分點（先相減再四捨五入）。'
        body += '；'.join(label+'最高'+extreme(col,max)+'、最低'+extreme(col,min)
                         for col,label in [(0,'高齡占比'),(3,'高齡人數'),(2,'總人口')])+'</p>'
    later = ''
    for label,url in maps:
        item = f'<p><b>{e(label)}</b><br>\n{link(url)}\n</p>'
        if local and '-dot-' in url:
            later += item
        else:
            body += item
    if rows:
        body += '<h2>本站整理值 · '+str(len(rows))+' 筆</h2>'
        body += '<pre>'+e('\n'.join('|'.join(map(str,row)) for row in [fields,*rows]))+'</pre>'
    if local:
        county=slug.split('-',1)[1]
        body+='<p>另查 '+link(base+'explore/2025-'+county+'.html',county+'各區出生、死亡與遷移數值及製圖連結')+'（全年登記）。</p>'
        body += later + '<p>'+RULE+'</p>'
    body += '<h2>資料說明與使用限制</h2>'+''.join('<p>'+e(s)+'</p>' for s in notes if s)
    write(slug,title,body)
    return START+slug+'.html'


def short_index(sections):
    """Keep every data link reachable when only the first 4 KiB are read."""
    topics = {
        'population': ('世界人口、健康、教育與網路', 'C02 C100 C102 C103 C104 C105 C106 C18 C29 C30 C37 C38 C50 C99 D101 D102 D107 D111 D112 D117'),
        'resources': ('世界農業、能源、礦產、保護區與降水', 'C110 C31 C51 C52 C75 C84 C85 C86 C87 C88 C92 D113 D115 G-WB5104'),
        'economy': ('世界所得、產業、就業與貿易', 'C05 C16 C20 C26 C32 C36 C40 C71 C72 C89 C90 D103 D105 D106 D108 D114 D118 D119 D120'),
    }
    groups = {}
    for title, links in sections.items():
        if title.startswith('世界'):
            for key, (label, ids) in topics.items():
                targets = tuple('maps/'+k+'.html"' for k in ids.split())
                groups[key] = (label, [a for a in links if any(t in a for t in targets)])
        else:
            slug, label = next(pair for prefix, pair in {
                '臺灣年底': ('ages','臺灣歷年鄉鎮人口與扶養比'),
                '臺灣人口': ('taiwan','臺灣人口、密度與臺中市高齡比例'),
                '2025': ('local', title.split('｜')[0]+'人口與高齡比例'),
                '臺灣農業': ('crops','臺灣農作物面積與產量'),
                '地形': ('terrain',title)
            }.items() if title.startswith(prefix))
            groups[slug] = (label, links)
    assert sorted(a for _, links in groups.values() for a in links) == sorted(a for links in sections.values() for a in links)
    (ROOT/'topics').mkdir(exist_ok=True)
    menu = []
    for slug,(title,links) in groups.items():
        path = 'topics/'+slug
        write(path,title,'<p>選擇資料，讀取原始來源與數值。核對年份、範圍及單位，再複製相符的完整製圖網址。未取得全部資料請勿排名。</p>'+' · '.join(links))
        assert links and (ROOT/(path+'.html')).stat().st_size <= 4096
        menu.append(link(START+path+'.html',title))
    return '<p>精簡目錄 · '+' · '.join(menu)+'</p>'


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
    write('index','按地區與指標找數值和地圖',short_index(sections)+body)
    return '<details class="fastmaps"><summary>依指標直接查數值與地圖</summary>'+body+'</details>'
