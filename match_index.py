"""Static, reversible geography and chart lookup for readers without JS."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from core_plot import TW_FIELDS

CHARTS = dict(map='分層設色圖', symbol='分級符號圖', points='事件點位',
              coordinates='經緯度示意', radius='震央環域', bar='長條圖',
              line='折線圖', scatter='散布圖', climate='氣候圖')
LABELS = dict(TW_FIELDS, line='折線圖', compare='同站兩期比較', climate='氣候圖', wet_days='雨日')
LIMIT = 24000


def load(path):
    return json.loads(Path(path).read_bytes())


def core_rows(site):
    for batch in load('core/index.json')['batches']:
        for item in load(batch['url'].removeprefix(site)):
            for plot, url in item['charts'].items():
                if url != site+'core.html?id='+item['id']+'&plot='+plot:
                    raise ValueError(url)
            yield item


def publish(site, groups):
    out = Path('match')
    out.mkdir(exist_ok=True)
    sections = defaultdict(list)
    def add(group, label, short, full):
        sections[group].append((label, short, full))

    cards = load('api/cards.json')
    routes = defaultdict(list)
    for row in load('api/charts.json'):
        p = row['params']
        url = row['url']
        if sorted(parse_qsl(urlsplit(url).query)) != sorted(p.items()):
            raise ValueError(url)
        area = p.get('county') or {'world':'全球','town':'臺灣鄉鎮市區','county':'臺灣縣市',
                                   'districts':'臺中市各區','':''}[row['geo']]
        desc = ' '.join([p['year'],area,CHARTS[p['chart']],row['title']])
        routes[p['id']].append((desc,url))
    stats = load('api/stat-maps.json')
    for key, row in load('api/stat-all.json').items():
        if parse_qsl(urlsplit(row['url']).query) != [('map',key)]:
            raise ValueError(key)
        area = stats['areas'].get(row['area'],row['area'])
        title = ' '.join([row['year'],area,stats['kinds'][row['kind']],row['title']])
        routes[row['id']].append((title,row['url']))
    assert set(routes)-set(cards)=={'ETOPO'}
    for k, card in list(cards.items())+[('ETOPO',dict(topic='land',title='地表高程與海深',
            url=site+'spatial/atlas.json',access='atlas'))]:
        title = k+' '+card['title']
        label = groups[card.get('browse',card['topic'])]
        if not routes[k]:
            assert card['access']=='source'
            add('source-'+card.get('browse',card['topic']),label+'｜僅供查來源',escape(title),title+' '+card['url'])
            continue
        title += '（須連線）' if card['access']=='live' else ''
        head = '<a href="'+escape(card['url'].removeprefix(site))+'">'+escape(title)+'</a>'
        # Each URL occurs verbatim in the plain directory. Split large cards across shards.
        for index,(desc,url) in enumerate(routes[k]):
            assert url.startswith(site)
            # A query alone would open match.html?id=… instead of the chart at the site root.
            short = '<a href="./'+escape(url[len(site):])+'">'+escape(desc)+'</a>'
            add('chart-'+card.get('browse',card['topic']),label+'｜地圖與圖表',(head+' · ' if index==0 else k+' ')+short,
                title+' '+desc+' '+url+' 原表 '+card['url'])

    labels = load('core/index.json')['groups']
    dictionary = dict(LABELS)
    for item in core_rows(site):
        k,g = item['id'],item['group']
        keys = list(item['charts'])
        names = item.get('indicators',{})
        dictionary.update(names)
        plots = ' '.join(keys) or '無預設圖'
        title = item['title']
        if g in ('climate','baseline'):
            title = item['theme']+' '+title.split('｜')[0]
        if g in ('profiles','regions'):
            title = title.split('｜')[0]
        line = ' / '.join([k,title,item['period'],plots])
        caption = labels[g]
        if g in ('profiles','regions'):
            caption += '（各指標可用年份依原表）'
        full = [line+' 原表 '+item['html']]
        for code,url in item['charts'].items():
            full.append(names.get(code,LABELS.get(code,code))+' '+url)
        add('core-'+g,caption,escape(line),'\n'.join(full))

    guide = ['指定地區、圖種與年份先查 '+site+'map-finder/index.txt\nGeoTeachAI 地區、年份、指標及製圖網址。依主題和卡號字典順序讀分頁，同一卡號可能跨頁。每筆只使用列出的設定。',
             '先核對範圍、期間與單位，原始來源請見原表。缺資料時不得以相近地區或年份代替。']
    html = []
    files = set()
    for group,rows in sorted(sections.items(), key=lambda pair: (pair[0].startswith('source'),pair[0].startswith('core'))):
        label=rows[0][0]
        rows.sort(key=lambda row:row[2].split()[0])
        header=label+'｜核對範圍、期間與單位。原表列有來源。\n'
        chunks=[]
        for _,short,full in rows:
            line=full+'\n'
            if not chunks or len((chunks[-1]+line).encode()) > LIMIT:
                chunks.append(header)
            chunks[-1]+=line
        links=[]
        for i,chunk in enumerate(chunks,1):
            assert len(chunk.encode())<=LIMIT
            f=out/f'{group}-{i}.txt'
            f.write_text(chunk)
            files.add(f)
            first=chunk.splitlines()[1].split()[0]
            last=next(line.split()[0] for line in reversed(chunk.splitlines()) if ' 原表 ' in line or group.startswith('source'))
            guide.append(f'{label} {i} {first}–{last} {site}{f}')
            links.append(f'<a href="{f}">{i}</a>')
        html.append('<details><summary>'+escape(label)+'</summary>完整網址分頁 '+' · '.join(links)+
                    '<pre>'+'\n'.join(x[1] for x in rows)+'</pre></details>')
    for old in out.glob('*-[0-9]*.txt'):
        if old not in files and old.read_text().splitlines()[0].endswith('｜核對範圍、期間與單位。原表列有來源。'):
            old.unlink()
    (out/'index.txt').write_text('\n'.join(guide)+'\n')
    return ('<details id="match" open><summary>依地區、年份和指標找製圖連結</summary>'
            '<p>請先確認年份、地區、統計單位及圖種。鄉鎮和縣市不可互換。沒有相符項目時請說明缺口，勿自行改參數。'
            '僅供查來源的卡片可讀 '+site+'data/{卡號}.html，沒有預設製圖網址。</p>'
            '<p>核心資料每列依序為代碼、主題、期間、可用選項。原表 '+site+'tables/{代碼}.html。'
            '只可用同一列列出的單一選項組合 '+site+'core.html?id={代碼}&amp;plot={選項}。'
            '世界指標的選項是可製圖年份。臺灣鄉鎮為全臺範圍。選項「無預設圖」只讀原表。'
            '其他選項：'+escape('、'.join(k+'='+v for k,v in dictionary.items()))+'</p>'+
            ''.join(html)+'</details>')
