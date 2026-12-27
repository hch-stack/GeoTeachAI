"""Generate searchable static curriculum and public card references."""
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
import json

def generate(cards,site,page,link,dump):
    source=json.loads(Path('curriculum.json').read_text())
    rows=source['items']
    assert len(rows)==len({i['code'] for i in rows})==280
    levels=list(dict.fromkeys(i['stage'] for i in rows))
    note='學習內容依國家教育研究院《十二年國民基本教育課程綱要 社會領域》。主題、配對及提醒由 GeoTeachAI 整理。資料可能只支援部分探究，請核對年代與地區。'
    body='<h1>依課綱找資料</h1><p>選學段與主題，點開學習內容就能看原始來源。也可以直接輸入關鍵字或課綱代碼。</p>'
    body+='<section class="panel"><div class="grid"><label>學段<select id="stage"><option value="">全部學段</option>'+''.join('<option>'+e(s)+'</option>' for s in levels)+'</select></label>'
    body+='<label>主題<select id="theme"><option value="">全部主題</option></select></label><label>學習內容或代碼<input type="search" id="keyword" placeholder="例如人口、颱風、地Ad-IV-2"></label></div><p><label><input type="checkbox" id="downloadable" style="width:auto;display:inline"> 只看有試算表的條目</label>　<button id="reset">清除條件</button></p><div role="status" id="matches">共 280 條</div></section>'
    body+='<p>國小涵蓋中、高年級社會領域，部分條目尚無地理資料。國中與普高列地理學習內容。</p>'
    reverse={}
    for item in rows:
        stage,theme,code,content=[item[k] for k in ('stage','topic','code','content')]
        ids=item['ids']=sorted(item['ids'],key=lambda k:cards[k]['access']!='csv')
        assert len(ids)==len(set(ids)) and set(ids)<=cards.keys()
        item['official']=source['source']+'#page='+str(item['page']+4)
        item['cards']=[]
        downloadable=sum(cards[k]['access']=='csv' for k in ids)
        body+=f'<details class="lesson" id="{e(code)}" data-stage="{e(stage)}" data-theme="{e(theme)}" data-csv="{downloadable}"><summary><small>{e(stage)} · {e(theme)} · {e(code)}</small><br><strong>{e(content)}</strong>　<small>'+((str(len(ids))+' 張參考卡'+(f' · {downloadable} 份試算表' if downloadable else '')) if ids else '尚待推薦')+'</small></summary>'
        if ids:
            body+='<p>還需另查或補充的部分　'+e(item['gap'])+'</p>'
            body+='<ul>'
        for k in ids:
            d=cards[k];origin=d['links'][0]
            reverse.setdefault(k,[]).append((code,content))
            item['cards'].append(dict(id=k,title=d['title'],access=d['access'],url=d['url'],sources=d['links']))
            body+='<li>'+link('data/'+k+'.html',k+' · '+d['title'])+'　'+link(origin,'原站 ↗ '+urlsplit(origin).hostname)
            if d['access']=='csv':body+='　'+link('samples/'+k+'.csv','下載 CSV')+' · '+e(d['period'])
            body+='</li>'
        if ids:body+='</ul>'
        body+=f'<p>'+link(item['official'],'課綱原文 · 第 '+str(item['page'])+' 頁')+'　'+link('participate.html?type=suggest&code='+code,'推薦這一條的資料')+'</p></details>'
    body+='<p>'+note+'　'+link(source['source'],'官方課綱 PDF')+'　'+link('api/curriculum.json','AI 對照表')+'</p><script defer src="curriculum.js"></script>'
    source['note']=note
    dump('api/curriculum.json',source)
    page('curriculum.html','依課綱找資料',body)
    return reverse
