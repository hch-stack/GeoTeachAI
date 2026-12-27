"""Bounded, plain-text navigation to all GeoTeachAI cards."""
from pathlib import Path
from urllib.parse import urlsplit
from html import escape
from itertools import groupby
from collections import Counter
import json

def publish(cards,groups,site):
    base=site+'guide/'
    root=Path('guide')
    root.mkdir(exist_ok=True)
    def put(path,lines):
        content='\n'.join(lines)+'\n'
        assert len(content.encode())<8000,path
        (root/path).write_text(content)
    routes={'全球自選區域':'spatial/explore.txt','潮位與太陽雙觀測':'review/paired.txt','自然地理疊圖':'spatial/nature.txt','地震與板塊':'spatial/summary.txt','花蓮地震四測網':'review/waveforms.txt','兩顆衛星植生指數':'review/sensors.txt','二氧化碳雙觀測':'review/independent.json','臺灣農業與測站等探究':'inquiry/guide.txt'}
    start=[f'GeoTeachAI｜{len(cards)} 張資料卡，先選主題，再按資料類型與摘要開啟短清單，最後讀單卡。','本站數值仍須核對單位、年期與範圍。原站線索不是已讀資料。僅引用實際讀到的內容，附來源及符合條件的製圖網址。']
    start.extend(k+' '+site+v for k,v in routes.items())
    manifest=[]
    buttons=[]
    for topic,label in groups.items():
        rows=[(k,d) for k,d in cards.items() if d['browse']==topic]
        header=[f'{label}｜{len(rows)} 張，依問題選最接近的一頁。', '標題摘錄只供找卡。單卡另有出處、限制和查核連結。']
        if topic in ('climate','water','land','taiwan','ecology','maps'):
            header.append('地形、流域、氣候與土壤 '+site+'spatial/nature.txt')
        if topic=='land':header.extend(['地震與火山 '+site+'spatial/summary.txt','四個測網 '+site+'review/waveforms.txt'])
        if topic=='ecology':header.append('衛星觀測 '+site+'review/sensors.txt')
        if topic=='climate':header.append('兩套 CO₂ 觀測 '+site+'review/independent.json')
        entry=dict(topic=label,count=len(rows),url=base+topic+'.txt',pages=[])
        for typ,match in [('本站表格',lambda d:'csv' in d),('連線查詢',lambda d:'ready' in d and 'csv' not in d),('原站線索',lambda d:'ready' not in d)]:
            chosen=[(k,d) for k,d in rows if match(d)]
            chosen.sort(key=lambda x:(urlsplit(x[1]['links'][0]).hostname,x[0]))
            for i in range(0,len(chosen),16):
                chunk=chosen[i:i+16]
                page=topic+'-'+str(len(entry['pages'])+1)+'.txt'
                body=[label+'｜'+typ+'。選擇符合地區與年期的單卡。']
                for k,d in chunk:
                    body.append(k+' '+d['title']+' '+site+('lite/' if 'ready' in d else 'cards/')+k+'.txt')
                put(page,body)
                desc='、'.join(dict.fromkeys(chunk[j][1]['title'][:18] for j in (0,len(chunk)//2,-1)))
                header.append(f'{typ} {len(chunk)} 張｜{desc} '+base+page)
                entry['pages'].append(dict(type=typ,count=len(chunk),examples=desc,url=base+page))
        assert sum(r['count'] for r in entry['pages'])==len(rows)
        put(topic+'.txt',header)
        manifest.append(entry)
        start.append(header[0].split('，')[0]+' '+entry['url'])
        buttons.append(f'<p><button type="button" data-copy="guide-{topic}">複製</button>　<a href="guide/{topic}.txt">{escape(label)}（{len(rows)} 張）</a><span hidden id="guide-{topic}">{entry["url"]}</span></p>')
    put('start.txt',start)
    (root/'index.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
    return ''.join(buttons)
