"""Regenerate the script-free teacher and AI question index."""
import json
from pathlib import Path
from html import escape

root=Path(__file__).parent
def read(k):
    return json.loads((root/(k+'.json')).read_text())

def render():
    banks={**read('banks'),**read('practice')}
    base='https://hch-stack.github.io/GeoTeachAI/exam.html?'
    out=['''<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>填圖考卷速查｜GeoTeachAI</title>
<style>body{font:17px/1.8 system-ui;margin:2rem auto;padding:0 5%;max-width:48rem;color:#203d34;background:#faf9f4;overflow-wrap:anywhere}a{color:#075b4a}section{background:white;padding:1em;border-radius:16px;margin:1em 0}h2{margin:0;font-size:1.2em}code{color:#72501b}</style>
<a href="../">GeoTeachAI</a> ／ <a href="../exam.html">開啟組卷</a> ／ <a href="exam.txt">課綱與來源</a>
<h1>填圖考卷速查</h1><p>跨圖層讀圖練習已支援黑白甲乙卷，專用網址 https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=tw 。臺灣地形河川、地震與人口密度用 tw。世界緯度及自然環境搭配國家統計時，將 tw 換為可耕地 agriculture、製造業占 GDP industry、都市人口年成長率 population、港口貨櫃量 transport、貿易占 GDP trade。固定卷不加年級。請列出完整純文字網址，單獨的 stats.html 或 exam.html 無法產生跨圖層卷。</p>
選年級，從同一列挑主題，再指定每卷題數。開啟後可在「我的題庫」勾選範圍。教師網址含解答線索，學生請用 PDF。
<p>AI 請提供一條完整網址。只列要考的 topics，每主題 1 至 6 題，不超過候選數。grade 填 5 至 12，可省略 course。預設黑白甲乙卷，單卷 pair=0，彩色 style=color。level=easy、normal、hard 分別為入門、標準、挑戰。balance=1 平衡配題，seed 為 1 至 10 位數字。</p>
限定範圍加 pool，各主題以逗號隔開，題點用半形句點分開。使用代碼或唯一完整中文名稱，同名請用代碼。未列入 pool 的主題可抽該主題全部題點。兩卷完全不重複須每主題至少雙倍候選。若條件衝突請明說，不要放寬限制。''']
    def link(q):
        url=escape(base+q)
        return f'<p><a href="{url}">{url}</a></p>'
    out.append(link('grade=8&topics=hill:1,plain:1&pool=hill:苗栗丘陵.恆春丘陵&pair=1'))
    out.append('<h2>可搭配的主題</h2>')
    for c in read('courses'):
        out.append(f'<div>{min(c["grades"])}–{max(c["grades"])} 年級 · {c["id"]} · '+ ' '.join(f'<a href="#{k}">{k}</a>' for k in c['topics'])+'</div>')
    for k,v in banks.items():
        grade=next(c['grades'][0] for c in read('courses') if k in c['topics'])
        items=v['items']
        out.append(f'<section id="{k}"><h2>{v["title"]} · {k}（{len(items)}）</h2>')
        out.append('　'.join(escape(d['name'])+' '+(escape(str(d['source']))+' ' if k=='climate' else str(d['ll'])+' ' if k in ('wind','zones','potential') else '')+f'<code>{i}</code>' for i,d in items.items()))
        out.append(link(f'grade={grade}&topics={k}:1&pool={k}:'+'.'.join(list(items)[:2])+'&pair=1')+'</section>')
    return '\n'.join(out+['</html>\n'])

if __name__=='__main__':
    (root/'assign.html').write_text(render())

def compact():
    banks={**read('banks'),**read('practice')}
    topics='plain basin hill shore lake river canal strait monthly'.split()
    return '限定題點可直接用下列代碼。monthly 是 103 個城市的氣候圖，與 climate 的 6 個氣候植被題不同。'+'。'.join(k+' '+' '.join(d['name']+'='+i for i,d in banks[k]['items'].items()) for k in topics)+'。'
