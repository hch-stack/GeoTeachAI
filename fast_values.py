"""Small, script-free snapshots from the same verified rows as the full tables."""
from html import escape
import json
from pathlib import Path

BASE = 'https://hch-stack.github.io/GeoTeachAI/'
OUT = Path('quickdata')


def read(path):
    return json.loads(Path(path).read_bytes())


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def publish():
    OUT.mkdir(exist_ok=True)
    directory = {}
    compact = []
    groups = {}
    for town in read('comparedata/index.json')['towns']:
        d = read('comparedata/'+town['code']+'.json')
        groups.setdefault(d['name'][:3], []).append(d)
    assert len(groups) == 22
    for county, towns in groups.items():
        years = towns[0]['years']
        title = county+'各鄉鎮市區高齡占比與人口變化'
        note = ('2018 → 2025 年底戶籍人口。高齡占比為 65 歲以上人數除以總人口，'
                '變動以未取整的比率相減後再四捨五入。人口變化率以 2018 年為基準。')
        refs = {y+' 高齡占比地圖':years[y]['charts']['senior_pct'] for y in ['2018','2025']}
        refs['內政部戶政司'] = years['2025']['sources'][0]
        fields = ['地區','2018 人口','2018 高齡人數','2018 %','2025 人口','2025 高齡人數','2025 %',
                  '變動百分點','人口增減（人）','人口變化率 %','逐年表']
        rows, line = [], []
        for d in towns:
            a, b = d['rows'][0], d['rows'][-1]
            delta = d['change_2018_2025']
            diff = delta['senior_percentage_points']
            line.append(f"{d['name'][3:]} {a[5]}/{b[5]}/{diff:+.2f}")
            rows.append([d['name'],a[1],a[4],a[5],b[1],b[4],b[5],diff,delta['population'],
                         round(100*delta['population']/a[1],2),d['html']])
        key = 'tw-'+towns[0]['code'][:5]
        directory[county] = save(key,title,note,refs,fields,rows)
        compact.append('<p>'+link(directory[county],county)+' '+escape(' · '.join(line))+'</p>')
    rows = []
    stations = []
    for folder in ['weather','weatherplus']:
        root = Path('library/spatial')
        for c in read(root/folder/'index.json'):
            assert c['period']=='1991–2020'
            a,b = read(root/c['json'])['rows'][::6]
            assert (a[0],b[0])==(1,7)
            name = c['title'].split('｜')[0].replace('PERTH AIRPORT','機場 PERTH AIRPORT')
            chart = BASE+'core.html?id='+c['id']+'&plot=climate'
            rows.append([name,a[1],a[5],b[1],b[5],c['source'],BASE+'tables/'+c['id']+'.html',chart])
            stations.append(f'{name} {a[1]}/{a[5]}、{b[1]}/{b[5]}')
    climate = '1991–2020 測站平均月降水量（mm）及有效年數'
    note = 'NOAA GHCN-Daily v3，Menne et al. (2012)。GeoTeachAI 按月計算，至少 27 個完整年份。各月有效年份可能不同，僅代表該站，不能推論全國或長期趨勢。'
    directory['測站'] = save('rain',climate,note,{},['測站','1 月 mm','1 月年數','7 月 mm','7 月年數','原始觀測','全年表','氣候圖'],rows)
    directory.update({'世界人口':BASE+'comparedata/population.html','巴西普查與世界銀行':BASE+'comparedata/brazil.html',
                      '其他主題':BASE+'tables/index.html'})
    (OUT/'index.json').write_text(json.dumps(directory,ensure_ascii=False,indent=2))
    top = ('<p>'+link(directory['測站'],climate)+'。1 月 mm/年數、7 月 mm/年數。NOAA GHCN-Daily 測站統計，僅代表該站。</p><p>'+
           escape(' · '.join(stations))+'</p><p>內政部戶政司 · 各地年底 65 歲以上占比，依序為 2018 % / 2025 % / 增減百分點（依原始人數計算）。點縣市查原值。'+
           ' '.join(link(url,label) for label,url in refs.items())+'</p>')
    return '<details><summary>直接查各地高齡占比與測站降水量</summary>'+top+''.join(compact)+'</details>'


def save(key,title,note,refs,fields,rows):
    url = BASE+'quickdata/'+key
    data = dict(title=title,note=note,links=refs,fields=fields,rows=rows)
    (OUT/(key+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
    body = ('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>'+escape(title)+'｜GeoTeachAI</title><style>body{font:16px/1.7 system-ui;color:#204436;max-width:76rem;margin:4% auto;padding:0 1rem}a{color:#006859}div{overflow:auto}table{border-collapse:collapse}td,th{white-space:nowrap;padding:.55rem;text-align:right;border-bottom:1px solid #ccdcd1}th,td:first-child{background:#edf5ee}td:first-child{position:sticky;left:0;text-align:left}h1{font-size:1.45rem}</style>'
            +link(BASE+'read.html','GeoTeachAI / 全部主題')+'　'+link(url+'.json','讀取 JSON')+'<h1>'+escape(title)+'</h1><p>'+escape(note)+'</p>'+
            '　'.join(link(v,k) for k,v in refs.items())+'<div><table><thead><tr>'+''.join('<th>'+escape(f)+'</th>' for f in fields)+'</tr></thead><tbody>')
    for row in rows:
        body += '<tr>'+''.join('<td>'+(link(str(v),f) if str(v).startswith('https://') else escape(str(v)))+'</td>' for f,v in zip(fields,row,strict=True))+'</tr>'
    # Text-only readers may drop href attributes. Keep actionable URLs visible.
    charts = [(name,url) for name,url in refs.items() if '&plot=' in url]
    if '氣候圖' in fields:
        charts.extend((row[0],row[fields.index('氣候圖')]) for row in rows)
    body += '</tbody></table></div><h2>可直接開啟的製圖網址</h2>'
    for label,chart in charts:
        body += '<p style="overflow-wrap:anywhere">'+escape(label)+'<br>'+link(chart,chart)+'</p>'
    (OUT/(key+'.html')).write_text(body+'</html>')
    return url+'.html'
