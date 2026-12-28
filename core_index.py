"""Derive short topic directories from the local catalog."""
from core_build import read,save,base,groups
from collections import defaultdict
def publish():
    idx=read('core/index.json')
    lookup=defaultdict(dict)
    for row in read('core/search.json'):
        key,slug,group,theme,title,words=row
        lookup[group].setdefault(theme,{}).setdefault(slug,[]).append([key,title,words])
    guide=dict(resources=base+'library/resources/index.json',entry=base+'read.html',instructions='選下方主題 → 依地區或類別找到卡號與批次 → 讀批次中的 json 或 csv。先核對期間、單位、適用限制及來源，再從 charts 選對應網址。跨期氣溫請從歷史測站讀 comparison 及 charts.compare，後期減前期。氣候圖請查 weather，鄉鎮高齡化查 ages，全年淨遷移查 annual。resources 是其他來源，先取得原值再計算，區域統計採官方彙總，鄉鎮全年登記數不可當作比率。若單檔無法讀取，回傳 page 讓瀏覽器自動取同版備份。不要把同源備份視為交叉查證。',topics=[],full=base+'core/index.json')
    for group,by_theme in lookup.items():
        themes=[]
        for i,(name,pages) in enumerate(by_theme.items()):
            url=base+'core/'+group+'-keys-'+str(i)+'.json'
            batches=[dict(url=base+'core/'+slug+'.json',cards=cards) for slug,cards in pages.items()]
            if len(batches)==1:url=batches[0]['url']
            else:save('core/'+group+'-keys-'+str(i)+'.json',dict(columns=['id','title','keywords'],batches=batches))
            themes.append(dict(name=name,url=url))
        save('core/'+group+'.json',themes)
        guide['topics'].append(dict(label=groups[group],count=idx['counts'][group],url=base+'core/'+group+'.json'))
    save('core/guide.json',guide)
    publish_resources()
def publish_resources():
    from html import escape
    from pathlib import Path
    sections=defaultdict(list)
    for r in read('library/resources/index.json'):
        assert all(r[k].startswith('https://') for k in ('url','source'))
        item={k:escape(str(v)) for k,v in r.items()}
        sections[r['group']].append((
            '<details><summary>{title} · {provider}</summary><p>{method}</p>'
            '<p>取用限制　{limit}</p><p>授權　{rights} · {license} <a href="{terms}">條款</a></p>'
            '<p><a href="{source}">來源說明</a>　<a href="{url}">查閱原始服務（{format}）</a></p></details>'
        ).format(**item))
    head=('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
          '<title>更多原始資料來源｜GeoTeachAI</title><link rel="stylesheet" href="style.css"><main class="narrow">'
          '<a href="core.html">← 核心資料庫</a><h1>更多原始資料來源</h1>'
          '<p>選一個主題，先看適用範圍和授權，再前往來源網站。部分服務提供大型檔案。</p>'
          '<a href="library/resources/index.json">給 AI 的來源清單</a>')
    Path('resources.html').write_text(head+''.join('<h2>'+escape(g)+'</h2>'+''.join(items) for g,items in sections.items())+'</main></html>',encoding='utf-8')

if __name__=='__main__':publish()
