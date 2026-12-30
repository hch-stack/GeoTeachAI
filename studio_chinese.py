"""Generate stable Chinese routes from verified maps. Only unique labels can draw."""
import re
from collections import defaultdict
from urllib.parse import quote
from studio_catalog import SITE,ROOT,page,link,dump,read
from studio_routes import LABELS

def publish(maps,catalog,stats):
    index={}
    topics=defaultdict(list)
    for slug,row in maps.items():
        key=row['id']
        kind=row['method'].split('，')[0]
        title=row['title'].replace(' · 分位數','').replace('（%）','')
        area=row['area'].replace('各經濟體','')
        if key=='C08':
            area=stats[slug]['county'] or ('臺灣縣市' if stats[slug]['geo']=='county' else '臺灣鄉鎮')
            title='2025年'+area+dict(rate='高齡人口比例',total='總人口',age65='高齡人口人數')[stats[slug]['metric']]
        elif key=='C49':title='2025年臺中市高齡人口比例（戶政司單市表）'
        elif key=='G-WB5104':title=area+'長期平均年降水量'
        elif key=='T36114':title='2025年臺灣鄉鎮人口密度'
        elif key=='ETOPO':title=area+'地形與海深'
        elif key=='TWCR'+row['year']:title=row['year']+'年臺灣縣市刑案發生率'
        elif area not in title and area!='依樣本範圍':
            title=area+' '+title.replace('世界各經濟體｜','')
        label=re.sub(r'\s+','',title.replace('｜','').replace(' · ',''))
        if key.startswith('SURFACE'):
            label=area+'高程與海深'
        if kind=='位置圖':
            label=label.removesuffix('定位圖').removesuffix('位置')
        if kind=='剖面路線圖':
            label=label.removesuffix('剖面取樣路線').removesuffix('地形與海底剖面')
        if kind=='範圍圖':label=label.removesuffix('經緯度外框')
        if row['year'].isdigit() and key not in ('G-WB5104','ETOPO') and not key.startswith('SURFACE'):
            yr=row['year']
            label=yr+'年'+re.sub(yr+'年?', '',label)
        if kind not in label:label+=kind
        if label in index:label+='（'+key+'）'
        assert label not in index,label
        index[label]=slug
        topic=catalog[key]['topic'] if key in catalog else '地形與土地覆蓋格網'
        url=SITE+'studio.html?製圖='+quote(label,safe='').replace('%20','')
        from html import escape
        topics[topic].append('<li>'+link(url,label)+'<small>'+escape(row['year']+' · '+row['unit'])+' · '+link(ROOT+key+'.html','查來源與限制')+'<br>圖層 '+('、'.join(LABELS[c] for c in row['layers']) or '無')+'</small></li>')
    dump('zh.json',index)
    helptext='可用 https://hch-stack.github.io/GeoTeachAI/studio.html?需求=畫2025年臺灣縣市刑案發生率加河流 。找不到時查 https://hch-stack.github.io/GeoTeachAI/official/ 轉官方 CSV。或複製完整中文圖名，使用 studio.html?製圖=圖名，依該圖清單加 &amp;圖層=河川、臺鐵車站。鄉鎮尺度可加 &amp;範圍=臺中市豐原區。局部沒有選錄地物時不出圖。純底圖可用 studio.html?製圖=非洲空白地圖&amp;圖層=海岸線、赤道。年份、單位與限制請先查來源。'
    nav=''
    for i,(topic,items) in enumerate(sorted(topics.items()),1):
        base='zh-'+str(i)+'-'
        nav+='<li>'+link(ROOT+base+'1.html',topic)+' · '+str(len(items))+' 組</li>'
        pages='　'.join(link(ROOT+base+str(j//24+1)+'.html',str(j//24+1)) for j in range(0,len(items),24))
        for j in range(0,len(items),24):
            page(base+str(j//24+1)+'.html',topic,helptext+'<p>'+pages+'</p><ul>'+''.join(items[j:j+24])+'</ul>'+pages)
    local=read('local-layers')['areas']
    navlocal=''
    for county in sorted({n[:3] for n in local}):
        names=[n for n in sorted(local) if n.startswith(county)]
        file='local-'+quote(county)+'.html'
        navlocal+=link(ROOT+file,county)+'　'
        rows=''
        for name in names:
            layers='、'.join(LABELS[k] for k in local[name])
            rows+='<li>'+name+' · '+(layers or '僅統計底圖')+'</li>'
        page('local-'+county+'.html',county+'鄉鎮市區可用圖層','僅適用鄉鎮統計圖。使用 &amp;範圍=完整地名，不得將縣市統計值當作鄉鎮數值。未列地物不代表當地沒有。<ul>'+rows+'</ul>')
    page('zh.html','用中文組合製圖網址',helptext+'<details><summary>查各鄉鎮市區可用圖層</summary>'+navlocal+'</details>'+'<p>'+link(SITE+'studio.html?製圖=2025年臺中市高齡人口比例&圖層=河川、臺鐵車站','臺中市高齡人口比例與河川、車站')+'</p><ul>'+nav+'</ul>'+link(ROOT+'zh.json','中文圖名索引 JSON'))
