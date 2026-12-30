"""AI and teacher views of the same reviewed curriculum exercises."""
from workshop.publish import root,read
from workshop.edition import base
from html import escape as esc
import json

# Explicit selections, never infer local coverage from the subject alone.
limits={
 'monthly':{'Ac4':'基隆 臺北 恆春','Ba4':'上海 昆明 烏魯木齊','Bc4':'伯斯 基督城 麥克默多站附近','Bd4':'東京 新潟 首爾','Be4':'曼谷 孟買','Bf4':'貝魯特 亞歷山卓','Bg4':'奈洛比 金夏沙','Bh4':'倫敦 莫斯科','Bi4':'溫哥華 瑪瑙斯','Ca5':'基隆 恆春','Cd5':'伯斯 達爾文 基督城','Ce5':'亞歷山卓 貝魯特','Cg5':'洛杉磯 丹佛','Ch5':'金夏沙 瑪瑙斯'},
 'landforms':{'Ba4':'華北平原 青藏高原','Bc4':'大分水嶺 澳洲西部高原','Be4':'喜馬拉雅山脈','Bf4':'阿特拉斯山脈','Bg4':'剛果盆地 衣索比亞高原','Bh4':'阿爾卑斯山脈 烏拉山脈','Bi4':'洛磯山脈 安地斯山脈','Cd5':'澳洲西部高原 大分水嶺'},
 'river':{'Ba4':'長江','Bh4':'多瑙河 伏爾加河','Bi4':'密西西比河 亞馬孫河'},
 'lake':{'Bg4':'維多利亞湖 坦干伊喀湖','Bh4':'貝加爾湖','Bi4':'蘇必略湖 的的喀喀湖'},
 'strait':{'Aa4':'臺灣海峽','Be4':'麻六甲海峽'},'canal':{'Bi4':'巴拿馬運河'},'wind':{'Be4':'西南季風 東北季風'}}
def selection(k,code,items):
    key=code[1:3]+('4' if 'Ⅳ' in code else '5')
    if k=='strait' and key=='Aa4' and not code.endswith('-3'):return []
    if k=='monthly' and key=='Ac4' and not code.endswith('-2'):return []
    names=limits.get(k,{}).get(key,'').split()
    by_name={d['name']:i for i,d in items.items()}
    return [by_name[n] for n in names]

def supplements():
    # A supplementary reading activity does not close a missing blank-map requirement.
    review=read('review7')
    links={}
    for code,activity in read('gaps8').items():
        assert review[code]['status']=='缺圖'
        assert set(activity)=={'title','note','url'} and all(activity.values())
        path,sep,query=activity['url'].partition('?')
        assert sep and query and path in {'inquiry.html','core.html','stats.html','spatial/explore.html','index.html'}
        links[code]=dict(activity,url=base+activity['url'])
    return links

def supplement_panel(activity):
    return ('<p class="map-supplement"><strong>延伸讀圖</strong>　<a href="'+esc(activity['url'])+
            '">'+esc(activity['title'])+'</a><br>'+esc(activity['note'])+
            ' 此活動僅支援部分探究，尚缺完整對應的空白圖。</p>')

def generate(rows,result):
    extra=supplements()
    review=read('review7')
    assert set(review)=={r['code'] for r in rows}
    assert set(result)=={c for c,d in review.items() if d['status'] in ('可直接支持','延伸')}
    levels={'easy':'入門','normal':'標準','hard':'挑戰'}
    catalog={'source':json.loads((root.parent/'curriculum.json').read_text())['source'],'levels':levels,'guide':base+'workshop/v7.html','lessons':{}}
    for row in rows:
        c=row['code']
        catalog['lessons'][c]=dict(content=row['content'],stage=row['stage'],**review[c],exercises=result.get(c,[]))
        if c in extra:catalog['lessons'][c]['supplement']=extra[c]
    (root/'catalog7.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':'))+'\n')
    maps=read('regions')|read('nature')|read('extra7')
    top='''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>課綱與填圖｜GeoTeachAI</title><style>body{color:#213e33;background:#faf9f4;font:17px/1.75 system-ui;max-width:48rem;margin:auto;padding:1rem;overflow-wrap:anywhere}a{color:#075946}details{padding:.7rem 0;border-bottom:1px solid #ccc}summary{cursor:pointer}</style>'''
    html=top+'''<a href="../">首頁</a> ／ <a href="../curriculum.html?maps=1">依課綱找圖</a> ／ <a href="catalog7.json">完整對照表 JSON</a><p>跨圖層讀圖練習已支援黑白甲乙卷，專用網址 https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=tw 。臺灣地形河川、地震與人口密度用 tw。世界緯度及自然環境搭配國家統計時，將 tw 換為可耕地 agriculture、製造業占 GDP industry、都市人口年成長率 population、港口貨櫃量 transport、貿易占 GDP trade。固定卷不加年級。請列出完整純文字網址，單獨的 stats.html 或 exam.html 無法產生跨圖層卷。</p> ／ <a href="../check.html">核對 AI 組卷網址</a> · <a href="../inquiry.html">跨圖層讀圖</a><p>自然與人文跨圖層讀圖練習，直接給教師以下固定甲乙卷（每學段同卷，請依程度選用）。只接受 topic、pair、style，預設黑白甲乙卷，單卷加 &amp;pair=0，彩色加 &amp;style=color。<a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=tw">臺灣地形河川與人口密度</a> ｜ <a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=agriculture">可耕地與緯度</a> ｜ <a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=industry">製造業與緯度</a> ｜ <a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=population">都市人口年成長與緯度</a> ｜ <a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=transport">港口貨櫃與緯度</a> ｜ <a href="https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=trade">貿易與緯度</a></p>
<h1>填圖組卷 · 第七版</h1>請直接依規則組成網址，教師開啟後由瀏覽器執行 Python。不要宣稱已完成出圖。
<p>指定地名請保留中文，不用猜代碼。例如高一限上海和東京各一題單卷<br>https://hch-stack.github.io/GeoTeachAI/exam.html?grade=10&amp;topics=monthly:2&amp;only=上海,東京&amp;pair=0&amp;total=2</p>
<a href="v6.html">年級與題型代碼</a> · <a href="lessons-v6.json">課綱對應網址</a><br>年級 grade 為 5–12。甲乙卷 pair=1，單卷 pair=0。須完全不重複加 disjoint=1，各主題候選須為題數兩倍以上。total 是每卷總數。每主題最多 6 題。黑白 style=bw、彩色 style=color。難度 level=easy、normal、hard。only 要列出所有主題的完整限定名稱，重名或僅限部分主題用 pool，兩者擇一。未找到請說明未能查證。
<p><a href="v6.html">題型、年級組合與全部考點</a> · <a href="v6-charts.html">氣候與剖面</a> · <a href="v6-taiwan.html">臺灣</a> · <a href="v6-world.html">世界</a></p>
<h2>依學段查課綱</h2>各學段頁下方另有延伸讀圖活動，尚未補齊的空白圖仍列缺圖。<br>'''
    for level in ('Ⅱ','Ⅲ','Ⅳ','Ⅴ'):
        path='level-'+str('ⅡⅢⅣⅤ'.index(level)+2)+'-7.html'
        html+=f'<a href="{path}">第 {level} 學習階段</a>　'
        body=top+'<a href="v7.html">回組卷速查</a><h1>第 '+level+' 學習階段</h1>年級為教學建議，延伸活動需另備資料。'
        for c,items in result.items():
            if level not in c:continue
            body+=f'<h2>{c} {esc(items[0]["content"])}</h2>'
            for item in items:
                body+='<p><a href="'+esc(item['url'])+'">'+('組卷' if item['kind']=='exam' else '空白圖')+' · '+esc(item['title'])+'</a> '+esc(item['note'])+'</p>'
        body+='<h2>延伸讀圖活動</h2>'
        for row in rows:
            c=row['code']
            if level in c and c in extra:
                body+='<h3>'+esc(c)+' '+esc(row['content'])+'</h3>'+supplement_panel(extra[c])
        (root/path).write_text(body+'</html>\n')
    html+='<h2>地區與自然地理單圖</h2>展開選圖。指定地點在網址加 &amp;places=名稱,名稱 並將 mode=blank 改為 mode=quiz。'
    for k,d in maps.items():
        html+=f'<details><summary>{esc(d["title"])}</summary><a href="../blank.html?region={k}&amp;mode=blank">開啟空白圖</a><p>'+'、'.join(esc(x[0]) for x in d['points'].values())+'</p></details>'
    (root/'v7.html').write_text(html+'</html>\n')
