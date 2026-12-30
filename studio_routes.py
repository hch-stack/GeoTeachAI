"""Static, bounded pages of exact links. Clients can stop at any complete row."""
from itertools import combinations
from collections import defaultdict
from html import escape
from studio_catalog import SITE, ROOT, OUT, read, link, page, dump

LABELS={'weather':'氣象署測站','rivers':'河川','latitude':'緯線','cities':'城市','places':'城鎮','rail':'臺鐵車站','streams':'補充河段'}

def publish(groups,catalog):
    world,tw=read('overlay-world'),read('overlay-tw')
    notes='選定資料後，直接複製符合要求的整行網址。逐一核對範圍、年份、圖種和附加圖層。沒有該組合請說明缺項。河段與城市為選錄，城鎮為選錄定位點，車站未列觀測日，不能視為列車路線或同年交通量。'
    sources={'world':{'rivers':world['source'],'cities':world['places']},
             'taiwan':{'weather':tw['weather_source'],'rivers':tw['source'],'streams':tw['source'],'places':tw['places_source'],'rail':tw['rail_source']}}
    dump('layers.json',dict(labels=LABELS,sources=sources,limits=notes))
    topics=defaultdict(list)
    count=0
    for key,rows in groups.items():
        title=catalog[key]['title'] if key in catalog else '地形與海深等值線'
        topic=catalog[key]['topic'] if key in catalog else '地形與土地覆蓋格網'
        base='mix-'+key
        def filename(i):
            return base+('-'+str(i+1) if i else '')+'.html'
        topics[topic].append(link(ROOT+filename(0),key+' '+title))
        parts=['']
        heads=[]
        for row in rows:
            label=row['area']+' · '+row['year']+' · '+row['title']+' · '+row['method']
            heading='<section><b>'+escape(label)+'</b><small>'+escape(row['limit'])+'</small>'
            chunk=heading
            layers=row['layers']
            for n in range(len(layers)+1):
                for combo in combinations(layers,n):
                    url=row['url']+('&layers='+','.join(combo) if combo else '')
                    if len(chunk.encode())>14200:
                        heads.append(row['area']+' '+row['year'])
                        if parts[-1]:parts.append('')
                        parts[-1]=chunk+'</section>'
                        parts.append('')
                        chunk=heading
                    chunk+='<p>'+('＋'.join(LABELS[c] for c in combo) or '原圖')+'<br>'+link(url,url)+'</p>'
                    count+=1
            chunk+='</section>'
            if len((parts[-1]+chunk).encode())>15500: parts.append('')
            if not parts[-1]:heads.append(row['area']+' '+row['year'])
            parts[-1]+=chunk
        nav='　'.join(link(ROOT+filename(j),str(j+1)+' '+h) for j,h in enumerate(heads)) if len(parts)>1 else ''
        ref=sources['taiwan' if rows[0]['overlay']==SITE+'overlay-tw.json' else 'world']
        refs=' · '.join(link(url,LABELS[k]+'來源') for k,url in ref.items() if k in rows[0]['layers'])
        for j,body in enumerate(parts):
            if len(parts)>9:
                nav='　'.join(link(ROOT+filename(i),str(i+1)+' '+heads[i]) for i in sorted({0,len(parts)-1,*range(max(0,j-2),min(len(parts),j+3))}))
            page(filename(j),key+' '+title,link(ROOT+key+'.html','統計或圖資來源')+' · '+link(rows[0]['data'],'製圖資料')+' '+refs+'<p>'+notes+'</p>'+nav+body+(nav if len(parts)<20 else ''))
    index=''
    for i,(topic,items) in enumerate(sorted(topics.items()),1):
        base='mix-topic-'+str(i)+'-'
        index+='<li>'+link(ROOT+base+'1.html',topic)+' · '+str(len(items))+' 張</li>'
        nav='　'.join(link(ROOT+base+str(j//45+1)+'.html',str(j//45+1)) for j in range(0,len(items),45))
        for j in range(0,len(items),45):
            page(base+str(j//45+1)+'.html',topic,nav+'<ul>'+''.join('<li>'+s+'</li>' for s in items[j:j+45])+'</ul>'+nav)
    quick=' · '.join(link(ROOT+'mix-'+k+'.html',t) for k,t in [('C08','臺灣人口'),('TWCR2025','刑案發生率'),('G-WB5104','長期降水'),('SURFACE22','全球地形'),('COVER21','土地覆蓋樣區'),('C45','蔬菜來源地')])
    page('mix.html','依主題找完整製圖網址',notes+'<p>'+quick+'</p><ul>'+index+'</ul>'+str(count)+' 組網址，含無附加圖層的原圖。'+link(ROOT+'layers.json','圖層來源與代碼'))
