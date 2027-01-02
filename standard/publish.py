"""Publish the same verified records for humans and non-JavaScript clients."""
from pathlib import Path
from html import escape as e
import json
D=Path('standard')
root='https://hch-stack.github.io/GeoTeachAI/'
base=root+'standard/'
courses={r['code']:r for r in json.load(open('api/curriculum.json'))['items']}
units=['全球氣候','全球洋流','臺灣氣候','臺灣地形','地形判讀','全球板塊','人口地理']
formats={'svg':'彩色','bw':'黑白印刷','practice':'學生練習','blank':'空白'}
slugs=['climate','ocean','taiwan-weather','relief','landforms','plates','population']
anchors=[0,6,1,2,3,4,5]  # preserve published section links
def publish():
    items=[]
    for path in sorted(D.glob('*/items.json')):
        for r in json.loads(path.read_text()):
            prefix=path.parent.name+'/'+r['id']
            r['course_refs']={code:courses[code]['url'] for code in r['codes']}
            r['files']={k:base+prefix+suffix for k,suffix in zip([*formats,'csv'],['.svg','-bw.svg','-practice.svg','-blank.svg','.csv'])}
            r['python']=base+path.parent.name+'/build.py'
            r['page']=base+'#'+r['id']
            r['csv_content']={'gyres':'圖號與名稱對照，非觀測','pacific':'震央清單，板塊線另見圖層','drifters':'觀測點與原表連結'}.get(r['id'],'概念對照，非觀測' if r['category'] in ('理論模型','概念示意圖') else '繪圖資料')
            if r['id'] in ('tw-ranges','tw-lowlands','tw-waterways'):r['csv_content']='定位點，不含底圖與河線'
            if r['id']=='tw-waterways':r['layers']=[root+'gis/tw-rivers.geojson']
            if r['id']=='isotherms':r['csv_content']='格網，每列由起始經度依步長向東排列（°C）'
            r['unit_index']=base+slugs[units.index(r['unit'])]+'.txt'
            if r['id']=='pacific':r['layers']=[root+'spatial/plates.geojson']
            items.append(r)
    items.sort(key=lambda r:units.index(r['unit']))
    note='課綱代碼供選圖參考。先看資料期間與限制。概念示意圖與理論模型不能當觀測值，練習與空白版不含預設題目。'
    txt=['GeoTeachAI 地理教學標準圖庫',note,'完整來源、課綱與四種圖版 '+base+'index.json']
    html=[(D/'template.html').read_text(),'<nav>'+''.join(f'<a href="#u{anchors[i]}">{u}</a>' for i,u in enumerate(units))+'</nav>']
    for i,u in enumerate(units):
        html.append(f'<h2 id="u{anchors[i]}"><small>0{i+1}</small> {u}</h2>')
        lines=[u+'｜'+note]
        txt.append(u+' '+base+slugs[i]+'.txt')
        for r in items:
            if r['unit']!=u:continue
            key=r['id']
            paths={k:v.removeprefix(base) for k,v in r['files'].items()}
            txt.append(r['title']+' '+r['files']['svg'])
            lines.extend([r['title']+'｜'+r['category']+'｜'+' '.join(r['codes']),r['limit'],r['source']+' '+r['url']])
            lines.extend(label+' '+r['files'][k] for k,label in {**formats,'csv':r['csv_content']}.items())
            lines.extend('補充來源 '+url for url in r.get('references',[]))
            lines.extend('圖層 '+url for url in r.get('layers',[]))
            links=''.join(f'<a download href="{paths[k]}">{v}</a>' for k,v in formats.items())
            refs='　'.join(f'<a href="../lessons/{Path(url).stem}.html">{code} {e(courses[code]["content"])}</a>' for code,url in r['course_refs'].items())
            urls=''.join(f' · <a href="{e(v)}">補充來源 {n}</a>' for n,v in enumerate(r.get('references',[]),1))
            html.append(f'''<article id="{key}"><a class="preview" href="{paths['svg']}"><img loading="lazy" alt="放大檢視{r['title']}" src="{paths['svg']}"></a>
<div><small>{r['level']}　/　{r['category']}</small><h3>{r['title']}</h3><div class="links">{links}</div>
<p>{e(r['limit'])}</p><details><summary>課綱、來源與資料下載</summary>{refs}<p><a href="{e(r['url'])}">{e(r['source'])}</a>{urls}</p>
<a download href="{paths['csv']}">{r['csv_content']} CSV</a>　<a href="{r['python'].removeprefix(base)}">Python 原始碼</a>　<a href="#{key}">圖件連結</a></details></div></article>''')
        (D/(slugs[i]+'.txt')).write_text('\n'.join(lines)+'\n')
    (D/'index.html').write_text('\n'.join(html)+'</main>')
    (D/'index.json').write_text(json.dumps(dict(note=note,items=items),ensure_ascii=False,indent=2))
    (D/'start.txt').write_text('\n'.join(txt)+'\n')
if __name__=='__main__':publish()
