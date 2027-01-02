"""Generate searchable static curriculum and public card references."""
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
import json, unicodedata

def map_supplements(site, extra):
    """Direct teachers to data rather than archived assessment worksheets."""
    current = {}
    for code,activity in extra.items():
        prefix=site+'inquiry.html?topic='
        if not activity['url'].startswith(prefix):
            current[code]=activity
            continue
        topic=activity['url'][len(prefix):]
        if topic=='transport':
            current[code]=dict(title='2015 年各國貨櫃港口運量原表',url=site+'data/C94.html',
                note='國家合計含轉運，無法定位個別港口或推斷設廠條件。')
            continue
        key={'agriculture':'C75-2022-value-shade-world','industry':'C16-2022-value-shade-world',
             'trade':'C72-2018-value-shade-world','population':'C100-2024-value-shade-world',
             'tw':'T36114-2025-density-shade-town'}[topic]
        if topic=='tw':
            title='2025 年底臺灣鄉鎮市區人口密度'
            note='僅呈現鄉鎮市區平均，無法推估個別地點的人口。'+{
                'Ca-Ⅱ-2':'地形差異須另查高程資料。',
                '地Ad-Ⅳ-1':'人口變化須另查其他年份。',
                '地Ib-Ⅴ-3':'不能代表地震發生時的暴露人口或災損，須另查事件當時的資料。',
                '地Mc-Ⅴ-3':'地形、河川及土地使用須另查，不可據此判定安全。'}[code]
        else:
            title=activity['title']
            note=activity['note'].replace('看三國地形，找出','比較各國統計，找出').replace('三國','各國')
        current[code]=dict(url=site+'stats.html?map='+key,title=title,note=note)
    return current

def generate(cards,site,page,link,dump):
    source=json.loads(Path('curriculum.json').read_text())
    rows=source['items']
    assert len(rows)==len({i['code'] for i in rows})==280
    from workshop.matching import publish
    from workshop.routing import supplements,supplement_panel
    extra=map_supplements(site,supplements())
    exercises=publish(rows)
    from workshop import atlas_courses
    atlas=atlas_courses.publish(rows,exercises,site)
    levels=list(dict.fromkeys(i['stage'] for i in rows))
    note='學習內容依國家教育研究院《十二年國民基本教育課程綱要 社會領域》。主題、配對及提醒由 GeoTeachAI 整理。資料可能只支援部分探究，請核對年代與地區。'
    body='<link rel="stylesheet" href="lesson44.css"><h1>依課綱找資料</h1><a href="studio.html">到地理製圖工坊選底圖與圖層</a><p>選學段與主題，點開學習內容就能看原始來源。也可以直接輸入關鍵字或課綱代碼。</p>'
    body+='<section class="panel"><div class="grid"><label>學段<select id="stage"><option value="">全部學段</option>'+''.join('<option>'+e(s)+'</option>' for s in levels)+'</select></label>'
    body+='<label>主題<select id="theme"><option value="">全部主題</option></select></label><label>學習內容或代碼<input type="search" id="keyword" placeholder="例如人口、颱風、地Ad-IV-2"></label></div><p><label><input type="checkbox" id="downloadable" style="width:auto;display:inline"> 只看有試算表的條目</label>　<label><input type="checkbox" id="mapped" style="width:auto;display:inline"> 只看有空白底圖的條目</label>　<button id="reset">清除條件</button></p><div role="status" id="matches">共 280 條</div></section>'
    body+='<p>國小涵蓋中、高年級社會領域，部分條目尚無地理資料。國中與普高列地理學習內容。</p>'
    from lesson44 import Lessons
    picks=Lessons(site,[r['code'] for r in rows])
    reverse={}
    Path('api/lessons').mkdir(exist_ok=True)
    lookup={'instructions':'依 code 或 alias 精確比對。讀 url，先查 task、practice（如有）、supplement（延伸讀圖，僅支援部分探究）、gap、method，再讀 cards。source 須回原站，csv 只支援部分問題。依欄位核算，從 charts 選完全符合的網址，無合適設定時明說。無資料不得猜值。','items':[]}
    body+='<p>先看推薦資料，再展開查證與分析方法。想用自己的 AI？按「複製給 AI」，貼到對話中。若讀不到網址，可自行下載試算表交給 AI。</p>'
    for item in rows:
        stage,theme,code,content=[item[k] for k in ('stage','topic','code','content')]
        ids=item['ids']
        assert len(ids)==len(set(ids)) and set(ids)<=cards.keys()
        item['official']=source['source']+'#page='+str(item['page']+4)
        item['cards']=[]
        downloadable=sum(cards[k]['access']=='csv' for k in ids)
        alias=unicodedata.normalize('NFKC',code)
        slug=alias.replace('地','G-')
        path='api/lessons/'+slug+'.json'
        item['url']=site+path
        item['alias']=alias
        item['selection']=picks.select(item,slug)
        if item['selection']['needed']:
            item['task']=item['selection']['activity']
            item['gap']=picks.review[code].get('gap',item['gap'])
            item['method']='核對以下證據，再判斷原始資料能回答到哪一步。'+item['selection']['needed']
            item['practice']=item['selection']['needed']
        downloadable=sum(bool(r.get('csv')) for r in item['selection']['resources'])
        item['status']='有試算表' if downloadable else ('到原站查資料' if ids else '課堂活動')
        lookup['items'].append({k:item[k] for k in ('code','alias','stage','content','status','url')})
        lookup['items'][-1]['page']=item['selection']['url']
        label=f'{downloadable} 份試算表' if downloadable else item['selection']['coverage']
        body+=f'<details class="lesson" id="{e(code)}" data-stage="{e(stage)}" data-theme="{e(theme)}" data-csv="{downloadable}"><summary><small>{e(stage)} · {e(theme)} · {e(code)}</small><br><strong>{e(content)}</strong>　<small>{label}</small></summary>'
        outlines=[m for m in exercises.get(code,[]) if m['kind']=='blank']
        if outlines:item['map_exercises']=outlines
        body+=picks.panel(item,slug)
        body+='<details><summary>分析方法、底圖與原始資料</summary>'
        if code in atlas:
            body+='<p class="map-exercises">'+link(atlas[code]['url'],'開啟現成底圖 · '+str(len(atlas[code]['maps']))+' 張')+'</p>'
        if outlines:
            item['map_exercises']=outlines
            body+='<details class="map-exercises"><summary>可用的空白底圖（'+str(len(outlines))+'）</summary>'
            for m in outlines:
                body+='<p>'+link(m['url'],m['title'])+'　'+e(m['note'])+'</p>'
            body+='</details>'
        if code in extra:
            item['supplement']=extra[code]
            body+=supplement_panel(extra[code])
        for heading,key in [('試著做','task'),('建議方法','method'),('還要查什麼','gap')]:
            if item['selection']['needed'] and key!='gap':continue
            body+='<p class="'+key+'"><strong>'+heading+'</strong>　'+e(item[key])+'</p>'
        if 'practice' in item and not item['selection']['needed']:
            label='試算步驟' if downloadable else '到原站怎麼查'
            body+='<p class="practice"><strong>'+label+'</strong>　'+e(item['practice'])+'</p>'
        if downloadable:body+='<p>試算表可能只涵蓋部分問題。點資料卡查看製圖選項。</p>'
        if not ids:body+='<p>這條尚無合適的地理資料卡。請用課堂情境練習，模擬數字須標明為假設。</p>'
        if ids:body+='<ul>'
        for k in ids:
            d=cards[k];origin=d['links'][0]
            reverse.setdefault(k,[]).append((code,content))
            card={field:d[field] for field in ('id','title','access','url','csv','charts','static_map','fields','period','unit','limit','count','terms','evidence') if field in d}
            card['sources']=d['links']
            if any(urlsplit(x).hostname in ('www.gbif.org','doi.org') for x in d['links']):
                card['warning']='部分網站限制自動讀取。可查同卡的原站 API，仍屬同一來源。'
            item['cards'].append(card)
            body+='<li>'+link('data/'+k+'.html',k+' · '+d['title'])+'　'+link(origin,'原站 ↗ '+urlsplit(origin).hostname)
            if d['access']=='csv':body+='　'+link('samples/'+k+'.csv','下載 CSV')+' · '+e(d['period'])
            body+='</li>'
        if ids:body+='</ul>'
        for ref in item['extra']:
            body+='<p>延伸閱讀　'+link(ref['url'],ref['title'])+'</p>'
        dump(path,dict(code=code,content=content,figure_fit=item['figure_fit'],**{k:v for k,v in item.items() if k not in ('code','content','figure_fit')}))
        body+='</details>'
        plan=item['selection']
        prompt=f"請協助我教{stage}「{code} {content}」。{plan['activity']}\n請開啟 {plan['url']} 或 {item['url']} 先看 selection.primary 與 resources，核對原始來源、地區、年份和單位。{plan['caution']}{item['gap']} 有合適資料時請用 Python 製圖，或提供符合條件的現成圖與完整製圖網址。缺資料請明說，勿推測數值或因果。"
        if plan.get('reading'):
            prompt+= '\n本題優先查閱原文。'+plan['reading']['title']+' '+plan['reading']['url']
        if plan.get('evidence'):
            prompt+='\n請對照原文查核這項線索。'+plan['evidence']+'\n查證網址　'+'　'.join(plan['references'])
        if plan['needed']:
            prompt+='\n請逐項說明能核對與待補的證據。'+plan['needed']
        if code in extra:
            prompt+='\n延伸讀圖僅供部分探究。'+extra[code]['title']+' '+extra[code]['url']+' '+extra[code]['note']
        body+=f'<button data-copy="ask-{slug}">複製給 AI</button>　'+link(path,'AI 資料入口')+f'<details><summary>查看提問內容</summary><pre id="ask-{slug}">'+e(prompt)+'</pre></details>'
        body+=f'<p>'+link(item['official'],'課綱原文 · 第 '+str(item['page'])+' 頁')+'　'+link('participate.html?type=suggest&code='+code,'推薦這一條的資料')+'</p></details>'
    body+='<p>'+note+'　'+link(source['source'],'官方課綱 PDF')+'　'+link('api/curriculum.json','AI 對照表')+'</p><script defer src="curriculum.js?v=45"></script>'
    picks.finish(dump)
    lookup['instructions']='現成圖查 figure_fit。direct 可直接讀圖，related 僅輔助，reason 說明缺口。兩者空白可另查資料。先讀 page 精簡網頁或 url 內的 selection。若有 reading 請先讀指定原文，evidence 是核對線索。primary 是優先資料，resources 含來源、圖層與製圖範例，範例不代表整題答案。'+lookup['instructions']
    dump('api/lessons.json',lookup)
    source['note']=note
    dump('api/curriculum.json',source)
    page('curriculum.html','依課綱找資料',body)
    return reverse
