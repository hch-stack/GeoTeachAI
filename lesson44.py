"""Build a teaching selection alongside the stable, original card contract."""
from pathlib import Path
import json
from html import escape as e
from functools import lru_cache
from collections import defaultdict
from urllib.parse import urlparse

def read(path):
    return json.loads(Path(path).read_bytes())

def anchor(url,label):
    return f'<a href="{e(url)}">{e(label)}</a>'

class Lessons:
    def __init__(self, site, codes):
        self.site=site
        import figure_library
        self.fit=read('curriculum_fit.json')
        assert self.fit.keys()==set(codes)
        self.figures={r['id']:r for r in figure_library.records()}
        self.review=read('lesson-links.json')
        assert set(codes)==self.review.keys()
        self.layers={'spatial/'+r['file']:r for r in read('spatial/layers.json').values()}
        self.extracts=read('lessons/extracts.json')
        self.names=read('place-names.json')['stations']
        self.stock=defaultdict(list)
        for row in read('stock41/index.json'):
            self.stock[row['id']].append(row)
        for row in read('atlas45/index.json'):
            self.stock[row['ids'][0]].append(dict(title=row['title']+' · '+'、'.join(row['places']),
                url=site+'atlas45/index.html#'+row['ids'][0],**{k:site+row[k] for k in ('svg','bw','practice')}))
        self.pages=defaultdict(list)
        self.backlinks=defaultdict(list)
        Path('lessons').mkdir(exist_ok=True)

    @lru_cache(None)
    def card(self,k):
        row=read('shelf/item/'+k+'.json')
        assert row['id']==k
        title=self.names.get(k,'')+' '+row['title']
        r=dict(id=k,title=title.strip(),period=row['period'] or '依原站標示',unit=row['unit'],
               url=self.site+'digest/'+k+'.html',details=self.site+'shelf/item/'+k+'.json',
               source=row['sources'][0],quality=row['quality']['label'])
        if row.get('csv'):
            r['csv']=row['csv']
        proof=row['quality'].get('proof') or {}
        if proof.get('date'):
            r['checked']=proof['date']
        if self.stock[k]:
            first=self.stock[k][0]
            r['figure']={key:first[key] for key in ['title','svg','bw','url','practice'] if key in first}
        elif row['ready']:
            r['figure']=dict(title=title,svg=row['ready'][0],bw=row['ready'][1])
        settings=row['settings']
        choices=settings['charts']
        if choices:
            r['plot']=choices[0]
        if settings['plots']:
            key={'ages':'senior_pct','annual':'net_moves'}.get('ages' if k.startswith('AGE') else 'annual' if k.startswith('TWA') else '')
            if key not in settings['plots']:
                key=next(reversed(settings['plots'])) if k.startswith('WB-') else next(iter(settings['plots']))
            from routes41 import LABELS, WORLD
            names={**LABELS,**WORLD,'net_moves':'淨遷移人數','line':'折線圖','climate':'氣候圖'}
            label=key+' 年' if key.isdigit() else names.get(key,key)
            r['plot']=dict(title=label,key=key,url=settings['plots'][key])
        return r

    def layer(self,path):
        url=self.site+path
        if path in self.extracts:
            data=self.extracts[path]
            return dict(id=path,url=url,csv=url,details=self.site+'lessons/extracts.json',
                        **{k:data[k] for k in ('title','period','unit','source','quality','limit','license')})
        if path=='lessons/wals.csv':
            return dict(id=path,title='南島語言參考點｜阿美語、泰雅語、排灣語與毛利語',period='WALS v2020.6（版本，非調查年）',
                quality='四筆六欄已與版本原表核對',source='https://raw.githubusercontent.com/cldf-datasets/wals/v2020.6/cldf/languages.csv',
                csv=url,url=url,unit='十進位度，先經度後緯度',limit='Dryer 與 Haspelmath 主編（2013），WALS Online，CLDF v2020.6，CC BY 4.0。本站擷取四筆，點位不代表族群界線。',
                license='https://creativecommons.org/licenses/by/4.0/')
        if path=='inquiry/normal.csv':
            return dict(id=path,title='中央氣象署｜臺灣 25 站氣候平均值',period='1991–2020，新竹 1992–2020',
                quality='已逐值核對四張原表，使用前請確認版本',source='https://www.cwa.gov.tw/V8/C/C/Statistics/monthlymean.html',
                csv=url,url=url,unit='依指標分列')
        x=self.layers[path]
        return dict(id=path,title=x['title'],period=x['period'],quality='已核對檔案完整性',limit=x['limit'],
                    source=x['source'][0],url=url,details=self.site+'spatial/layers.json')

    def select(self,item,slug):
        code=item['code']
        cfg=self.review[code]
        ids=list(dict.fromkeys(cfg['ids']+item['ids']))
        resources=[self.layer(p) for p in cfg['files']]+[self.card(k) for k in ids]
        # A short classroom extract takes priority over the general source card.
        def order(r):
            if r['id'] in self.extracts:return 0
            if r['id']=='inquiry/normal.csv' and code!='地Cb-Ⅳ-1':return 0
            if r['id'] in cfg['ids']:return 1
            if r['id'] in cfg['files']:return 2
            return 3 if r.get('csv') else 4
        resources.sort(key=order)
        refs=cfg.get('refs',[])
        for i,r in enumerate(resources):
            if r['id'] in ('G-TW48B','G-TW48D') and code=='地Fa-Ⅴ-2':
                resources[i]=dict(r,source=read('shelf/item/'+r['id']+'.json')['sources'][2])
            if not refs or r['id'] not in cfg['ids']:continue
            sources=read('shelf/item/'+r['id']+'.json')['sources']
            matches=[url for url in refs if url in sources]
            if matches:
                names={'CU08':'非洲藝術對現代藝術的影響','H3902':'倭馬亞時期的藝術與建築',
                       'G-TW48A':'淹水潛勢圖｜12 小時 300 毫米（SHP）','CU06':'伊斯蘭藝術概論',
                       'CU07':'納斯里德王朝的藝術與建築','CU33':'毛利文化與土地關係'}
                resources[i]=dict(r,source=matches[0],title=names.get(r['id'],r['title']))
        if 'lessons/wals.csv' in cfg['files']:
            resources.sort(key=lambda r:r['id']!='lessons/wals.csv')
        primary=resources[0]['id'] if resources and cfg['category']!='保留' else None
        page=self.site+'lessons/'+slug+'.html'
        for key in ids:
            self.backlinks[key].append(code)
        return dict(primary=primary,ids=ids,resources=resources,
                    **{k:cfg[k] for k in ('evidence','reading') if k in cfg},
                    needed=cfg.get('needed',''),references=refs,activity=cfg['activity'],caution=cfg['limit'],
                    url=page,coverage='課堂活動' if not primary else '可下載試算' if any(x.get('csv') for x in resources)
                    else '圖層輔助' if cfg['files'] else '須查原站')

    def resource(self,r):
        label='下載圖層' if r['id'].startswith('spatial/') else '查看資料'
        links=[anchor(r['url'],label)] if r['url']!=r.get('csv') else []
        if r.get('csv'):links.append(anchor(r['csv'],'下載 CSV'))
        links.append(anchor(r['source'],'原始來源'))
        if r.get('license'):links.append(anchor(r['license'],'授權條款'))
        if r['id'] in self.extracts:links.append(anchor(r['details'],'節錄與署名'))
        if 'figure' in r:
            f=r['figure']
            links.append('同資料卡附圖（可能與這一課的地點或主題不同） · '+e(f['title'])+'（核對地區與期間）')
            links.extend([anchor(f['svg'],'現成圖'),anchor(f['bw'],'黑白圖')])
            if f.get('practice'):links.append(anchor(f['practice'],'練習圖'))
        if 'plot' in r:
            plot=r['plot']
            links.append(anchor(plot['url'],'開啟製圖'))
        note=r.get('limit','')

        if 'plot' in r: note+=' 製圖範例　'+r['plot']['title']
        if r.get('unit'): note+='　單位　'+r['unit']
        return ('<section class="pick"><b>'+e(r['title'])+'</b><br><small>'+e(str(r['period'])+' · '+r['quality']+' '+r.get('checked',''))+
                '</small><div>'+' '.join(links)+'</div>'+(f'<small>{e(note)}</small>' if note else '')+'</section>')

    def panel(self,item,slug):
        plan=item['selection']
        rows=plan['resources']
        fit=self.fit[item['code']]
        def view(k):
            f=self.figures[k]
            return dict(id=k,title=f['title'],svg=f['svg'],details=self.site+'gallery/item/'+k+'.json')
        summary={key:[view(k) for k in fit[key]] for key in ('direct','related')}
        summary['reason']=fit['reason']
        item['figure_fit']=summary
        caption='可直接讀圖' if fit['direct'] else '輔助讀圖' if fit['related'] else '尚缺合適的現成圖'
        picks='<p><b>'+caption+'</b>　'+e(fit['reason'])+'</p>'
        for kind,label in [('direct','直接'),('related','輔助')]:
            if summary[kind]:
                picks+='<p>'+label+'　'+' · '.join(anchor(f['svg'],f['title']) for f in summary[kind])+'</p>'
        if fit['direct'] or fit['related']:
            picks+='<p>'+anchor(self.site+'gallery/index.html?q='+item['alias'],'查看圖版、來源與限制')+'</p>'
        part='<section class="selection"><p><b>試著做　</b>'+e(plan['activity'])+'</p>'
        part+=picks
        if plan.get('evidence'):
            part+='<p><b>核對線索　</b>'+e(plan['evidence'])+'</p>'
        reading=plan.get('reading')
        if reading:
            part+='<p><b>先讀原文　</b>'+anchor(reading['url'],reading['title'])+'</p>'
        elif plan['primary']:
            part+='<h3>先看這份資料</h3>'+self.resource(rows[0])
        if plan['primary']=='lessons/wals.csv':
            import csv
            with Path('lessons/wals.csv').open(encoding='utf-8-sig') as f:
                points=list(csv.DictReader(f))
            part+='<p>四個參考點均屬南島語系。下列數字依序為經度與緯度（度）。</p><ul>'+''.join(
                '<li>'+e(f"{r['Name']}（{r['ID']}） {float(r['Longitude']):.2f}，{float(r['Latitude']):.2f}")+'</li>' for r in points)+'</ul>'
        if plan['needed']:
            part+='<p><b>查證時請記下　</b>'+e(plan['needed'])+'</p>'
            companions=[r for r in rows[1:] if r.get('csv')]
            if companions:
                part+='<p>搭配下載　'+'　'.join(anchor(r['csv'],r['title']+'（'+str(r['period'])+'，CSV）') for r in companions)+'</p>'
            shown={rows[0]['source']} if rows else set()
            if reading:shown.add(reading['url'])
            refs=[u for u in plan['references'] if u not in shown]
            if refs:
                def refname(u):
                    labels={'A0000001':'中華民國憲法','L0070021':'菸害防制法','H0070001':'國民教育法',
                            'J0170001':'消費者保護法','J0070017':'著作權法','nchdb.boch':'國家文化資產網',
                            'appeal.cpc':'行政院消費者保護會','chepb.gov':'彰化縣管制公告',
                            'DBADF028':'阿美族','67E3CC5A':'排灣族','5839F78F':'雅美族',
                            'maramataka':'毛利月曆','fairtrade/global':'公平貿易價格表（PDF）',
                            'fairtrade.net':'最低價格與溢價','stats.gov.cn/sj':'2023 年公報中文版',
                            'list/314/':'格拉納達','list/1223/':'馬六甲與喬治市','list/948/':'會安古城',
                            'dataset/133192':'臺北市污水處理原表','318622':'貝寧王國面具',
                            'the-art-of-the-umayyad':'倭馬亞時期藝術','nature-of-islamic':'伊斯蘭藝術概論'}
                    for pattern,name in labels.items():
                        if pattern in u:return name
                    if 'flood_200mm' in u:return '24 小時 200 毫米 SHP'
                    if 'flood_300mm' in u:return '12 小時 300 毫米 SHP'
                    if 'A0000010' in u:return '專屬經濟海域及大陸礁層法'
                    if 'A0000009' in u:return '領海及鄰接區法'
                    if 'railway.gov.tw' in u:return '臺鐵車站原表'
                    if 'opdadm.moi' in u:return '內政部鄉鎮統計原表'
                    if 'ncei.noaa.gov' in u:return '颱風路徑說明'
                    if 'cip.gov.tw' in u:return '原住民族委員會'
                    if 'sinica.edu.tw' in u:return '臺灣百年歷史地圖'
                    if 'planetarycomputer' in u:return '衛星影像資訊'
                    if 'esa-worldcover' in u:return '土地覆蓋原始圖檔（大型 TIFF）'
                    if 'nasrid' in u:return '納斯里德王朝藝術'
                    if 'african-influences' in u:return '非洲藝術的影響'
                    if 'LICENSE' in u:return '資料授權'
                    return urlparse(u).netloc.removeprefix('www.')
                part+='<p>延伸查證　'+'　'.join(anchor(u,str(i)+'. '+refname(u)) for i,u in enumerate(refs,1))+'</p>'
        if plan['caution']:
            part+='<p>'+e(plan['caution'])+'</p>'
        if plan['coverage']=='課堂活動':
            part+='<p>以課堂活動為主，無須搭配統計表。</p>'
        elif plan['coverage'] in ('須查原站','圖層輔助'):
            part+='<p>目前沒有可直接回答整題的試算表。'+e(item['gap'])+'</p>'
        others=rows[1:] if plan['primary'] and not reading else rows
        if others:
            part+='<details><summary>相關資料與圖層（'+str(len(others))+'）</summary>'
            part+=''.join(map(self.resource,others[:5]))
            if len(others)>5:
                part+='<details><summary>其餘參考資料</summary>'+''.join(map(self.resource,others[5:]))+'</details>'
            part+='</details>'
        part+='</section>'
        title=item['code']+'　'+item['content']
        self.pages[item['stage']].append((title,plan['url']))
        more=''.join(self.resource(r) for r in others)
        short=part.split('<details>')[0]+('</section>' if others else '')
        method='' if plan['needed'] else '<p>分析方法　'+e(item['method'])+'</p>'
        gap='' if plan['coverage'] in ('須查原站','圖層輔助') else '<p>仍待查證　'+e(item['gap'])+'</p>'
        self.write(slug,title,short+method+gap+
                   anchor(item['url'],'完整資料、圖層及限制 JSON')+' · '+anchor(item['official'],'課綱原文')+
                   ''.join('<p>'+anchor(x['url'],x['title'])+'</p>' for x in item.get('map_exercises',[]))+
                   ('<h2>延伸資料</h2>'+more if others else ''))
        return part

    def write(self,slug,title,body):
        Path('lessons/'+slug+'.html').write_text('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+'｜GeoTeachAI</title><link rel="stylesheet" href="../shelf/find.css"><link rel="stylesheet" href="../lesson44.css"><main><nav><a href="../">GeoTeachAI</a> / <a href="./">各學段</a> / <a href="../curriculum.html">課綱查詢</a></nav><h1>'+e(title)+'</h1>'+body+'</main></html>')

    def finish(self,dump):
        menu=[]
        for i,(stage,items) in enumerate(self.pages.items(),1):
            self.write('stage'+str(i),stage,''.join('<p>'+anchor(url,t)+'</p>' for t,url in items))
            menu.append('<p>'+anchor('stage'+str(i)+'.html',stage+' · '+str(len(items))+' 條')+'</p>')
        self.write('index','依學段找資料','<p><a href="../gallery/index.html">依課綱找現成圖</a></p><p>選學段與學習內容，先核對時間、適用範圍與限制。現成圖和製圖範例只呈現部分資料。</p>'+''.join(menu)+anchor('../api/lessons.json','逐條索引 JSON'))
        dump('api/by-card.json',dict(self.backlinks))
