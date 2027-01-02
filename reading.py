"""Build a navigable, script-free entrance to the existing tables and sources."""
from source_policy import POLICY
import json
import re
from html import escape
from pathlib import Path

from inquiry37 import BASE, ROOT, RULES

DIR = Path('read')
TOPICS = {
    'taiwan':'縣市、鄉鎮、人口、農業與地方統計',
    'climate':'測站、氣溫、風速、降水與氣候圖',
    'land':'海拔、剖面、地震、火山與板塊',
    'water':'河川、流域、水庫、取水與水資源',
    'ecology':'森林、農地、生態與保護區',
    'people':'人口結構、年齡、都市化與密度',
    'livelihood':'作物、能源、發電與用電',
    'economy':'所得、產業、貿易與運輸',
    'culture':'教育、政治、語言與人文地理',
    'maps':'空間分析、樣點、遙測與圖層',
    'other':'跨域主題與更多來源',
}
KINDS = {'csv':'有完整數值', 'live':'須連線取值', 'source':'只有來源，請另查原站'}
PAIRS = [
    ('fields','臺灣氣候與農業','25 站逐月雨量、雨日、氣溫、風速與 2025 縣市作物、稻穀產量',
     ['investigate/stations.txt','investigate/crops.txt'],'stations,crops',
     '氣象站是單點，農業是行政區統計。常年值不能代表特定年的天氣，無法單憑兩表判定因果。'),
    ('age','人口年齡與平均餘命','東亞 65 歲以上占比和世界各地出生時平均餘命',
     ['lite/C33.txt','lite/C29.txt'],'C33,C29','按地區代碼與年份配對。兩表可能共用人口估計，勿當作獨立查證。'),
    ('local','臺灣高齡人口','全臺鄉鎮市區和臺中市各區戶籍人數',
     ['lite/C08.txt','lite/C49.txt'],'C08,C49','同年同區可能重複。各區 65 歲以上人數加總除以總人口加總，不平均百分比。'),
    ('carbon','二氧化碳雙來源','茂納羅亞 NOAA 與 Scripps 月均值',
     ['investigate/co2.txt'],'co2','先看排除月份，再核對同站、同月及單位。'),
    ('nature','地形、河川與土地覆蓋','世界樣點、臺灣流域及地形剖面',
     ['spatial/inquiry36.txt','lite/Q04.txt','lite/ZE26.txt'],'Q04,ZE26',
     '這些表的分析單位不同。樣點、流域及剖面不能用表格順序配對。備援合併僅含河川及剖面。'),
    ('check','跨來源核對','測站、衛星、地震和全球人口密度查詢方法',
     ['investigate/checks.txt','investigate/density.txt'],'checks',
     '人口密度須連原站。備援合併僅含測站、衛星與地震查證。'),
]

def link(url, title):
    return f'<a href="{escape(url,quote=True)}">{escape(title)}</a>'

def write(site_paths, path, title, content):
    href=BASE+path
    home='地理教學 AI' if path=='read.html' else '全部主題'
    dest=BASE if path=='read.html' else BASE+'read.html'
    doc=f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}｜GeoTeachAI</title><link rel="canonical" href="{href}"><link rel="stylesheet" href="{BASE}style.css">
<link rel="stylesheet" href="{BASE}read/reading.css"></head>
<body><header><nav>{link(dest,'← '+home)}{link(BASE+'handoff.html','交給我的 AI')}</nav></header>
<main class="reader"><div class="kicker">GeoTeachAI　／　地理資料庫</div><h1>{escape(title)}</h1>
{content}</main><footer>GeoTeachAI　·　作者 HgeoH</footer></body></html>
"""
    Path(path).write_text(doc,encoding='utf-8')
    site_paths.append(href)
    return href

def linked_text(text):
    # Only promote complete, explicit HTTPS tokens. Escape all source labels and rows.
    parts=re.split(r'(https://[^\s<>"]+)',text)
    for j,t in enumerate(parts):
        parts[j]=link(t,t) if j%2 else escape(t)
    return '<pre>'+''.join(parts)+'</pre>'

def grouped(files,selection,notice):
    source=link(BASE+'handoff.html?cards='+selection+'#multi','已選好資料，開啟合併頁')
    chunks=[f'<p>{escape(notice)}</p><p>{source}</p>']
    for f in files:
        raw=Path(f).read_text().strip()
        caption=raw.splitlines()[0].split('｜')[0][:42]
        chunks.append('<section><h2>'+link(BASE+f,caption+' · 純文字')+'</h2>'+linked_text(raw)+'</section>')
    return ''.join(chunks)

def regional(cards,rows):
    # Include every small WDI table using the same schema. Never trim a larger table.
    sections=[]
    for k,d in cards.items():
        if k not in rows or not 0<len(rows[k])<=6 or d['fields']!=['地區','代碼','年份','數值','單位']:
            continue
        if not d['links'][0].startswith('https://data.worldbank.org/indicator/'):
            continue
        raw='\n'.join(' | '.join(r) for r in rows[k])
        sections.append('<section><h2>'+link(d['url'],k+' '+d['title'])+'</h2><p>'+
                        link(d['links'][0],'世界銀行 WDI · '+d['links'][0].split('/')[-1])+
                        '　'+escape(d['limit'])+'</p><pre>'+escape(raw)+'</pre></section>')
    if not sections:raise ValueError('缺少區域比較表')
    return ('<p>每表依序為地區、代碼、年份、數值及單位。只比較列出的地區和年份。兩個百分比相減的單位是百分點。</p>'
            '<p>來源為世界銀行 WDI 各指標及其上游機關，GeoTeachAI 節錄及翻譯。點選卡號查署名、授權、原表和製圖連結。</p>'+
            ''.join(sections))

def subject(key, cards, rows):
    items=['<p>點開卡號查看完整資料。先核對年份和單位，再引用原值。</p>']
    for a,label in KINDS.items():
        entries=[]
        for k,d in cards.items():
            if d['browse']!=key or d['access']!=a:continue
            loc=''
            if k in rows:
                names=list(dict.fromkeys(r[0] for r in rows[k]))
                if len(names)<=6 and d['fields'][0] in ('地區','樣點','國家'):
                    loc='、'.join(names)
                loc=' · '+str(len(rows[k]))+' 筆'+(' · '+loc if loc else '')
            entries.append('<li>'+link('../'+d['url'].removeprefix(BASE),k+' '+d['title'])+escape(loc)+'</li>')
        if entries:items.append('<h2>'+label+'</h2><ul>'+'\n'.join(entries)+'</ul>')
    return ''.join(items)

def publish(cards,groups,rows,paths,inline_values):
    DIR.mkdir(exist_ok=True)
    topics=[]
    packs=[]
    for slug,title,note,files,selected,notice in PAIRS:
        url=write(paths,'read/'+slug+'.html',title,grouped(files,selected,notice))
        packs.append(dict(title=title,scope=note,url=url,text=[BASE+f for f in files]))
    url=write(paths,'read/world.html','世界區域指標',regional(cards,rows))
    packs.insert(1,dict(title='世界區域指標',scope='各洲人口、森林、用水、農業、能源、經濟與社會統計',url=url))
    for key,label in groups.items():
        url=write(paths,'read/'+key+'.html',label,subject(key,cards,rows))
        topics.append(dict(title=label,scope=TOPICS[key],url=url,text=BASE+'investigate/'+key+'.txt'))
    fallback=BASE+'handoff.html?cards=stations,crops#multi'
    guide=('跨主題請分別開啟所需連結。先看合併表，未涵蓋時開啟主題，再點卡號讀完整資料。'
           '逐表列出讀到的數值、單位、年月與來源。尚未開啟的連結不能當作查證。'
           '讀不到時說明缺哪一表，提供已選好資料的連結。')
    index=dict(external_source_policy=POLICY,answers=BASE+'answers/index.txt',fast=BASE+'quickdata/index.json',core=BASE+'core/guide.json',stat_maps=BASE+'api/stat-maps.json',entry=BASE+'read.html',instructions=guide,checks=RULES,packs=packs,topics=topics,
               files=BASE+'investigate/index.json',cards=BASE+'api/cards.json',
               handoff=dict(example=fallback,allowed='1–8 unique card IDs or stations, crops, co2, checks'))
    (DIR/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')
    def links(group):
        return '<div class="routes">'+''.join('<a href="'+item['url']+'"><strong>'+escape(item['title'])+
              '</strong><span>'+escape(item['scope'])+'</span></a>' for item in group)+'</div>'
    import gis_catalog
    first=(gis_catalog.compact()+'<p>查全庫原值、來源與 Python 網址 '+link(BASE+'answers/index.txt',BASE+'answers/index.txt')+'</p><p>各鄉鎮高齡占比與測站降水已列在本頁，查原始人數及製圖網址可按縣市或測站。'+link(BASE+'quickdata/index.json','分區短表目錄')+'</p><p>'+link(BASE+'tables/summary.json','先查數值摘要（測站降水、兩期溫差、鄉鎮與世界人口）')+'　'+link(BASE+'tables/index.html','直接讀取全部數值與來源')+'　'+link(BASE+'comparedata/index.html','鄉鎮歷年、各國與跨來源比較')+'</p><p>'+link(BASE+'core/guide.json','核心資料庫短目錄')+' · '+link(BASE+'core/nature.json','地形剖面')+'　'+link(BASE+'core/climate.json','測站月均溫')+'　'+link(BASE+'core/taiwan.json','鄉鎮人口與遷移')+'　'+link(BASE+'core/profiles.json','各國歷史資料')+'　'+link(BASE+'core/world.json','世界指標')+'　'+link(BASE+'core/baseline.json','歷史氣溫對照')+'　'+link(BASE+'core/regions.json','世界區域統計')+'　'+link(BASE+'core/annual.json','臺灣鄉鎮全年統計')+'　'+link(BASE+'core/ages.json','鄉鎮高齡與扶養比')+'　'+link(BASE+'core/weather.json','氣候圖與雨日')+'　'+link(BASE+'library/resources/index.json','更多圖層和人文資料來源')+'。按地區或主題選卡，讀取 json 或 csv，核對期間、單位及來源，從 charts 複製對應網址。'+link(BASE+'core.html','教師查詢')+'</p><p>'+link(BASE+'api/stat-maps.json','統計地圖目錄')+' · 按卡號讀 links，核對年份與範圍後提供 url。'+link(BASE+'stats.html','瀏覽器直接畫圖')+'</p><p>'+guide+'</p><h2>一次取得多份資料</h2>'+links(packs)+
           '<details><summary>站內資料不足時</summary><p>'+POLICY+'</p></details><h2>依主題進入資料卡</h2>'+links(topics)+
           '<h2>如何取用</h2><p>'+RULES+'</p><p>若無法連續開網頁，可把 1 至 8 個已查到的卡號用半形逗號隔開，置於 cards= 和 #multi 之間。'
           '也可用 stations、crops、co2、checks。例子為 '+link(fallback,fallback)+' 。</p>'+
           '<p>'+link(BASE+'ready.txt','原有文字摘要與製圖連結')+'　'+link(BASE+'read/index.json','程式用短目錄')+
           '　'+link(BASE+'investigate/index.json','全部卡號與合併檔')+'　'+link(BASE+'spatial/guide35.txt','空間分析方法')+'</p>')
    # Retain the existing frequently used figures if a reader cannot follow links.
    text=Path('ready.txt').read_text()
    start=text.index('中央氣象署 C11 測站')
    stop=text.index('未說明的缺漏',start)
    first+=inline_values+'<h2>常用數值摘錄</h2>'+linked_text(text[start:stop])
    write(paths,'read.html','從問題找資料',first)
