"""Short static index for readers that only keep the beginning of a document."""
from html import escape
from workshop.publish import read,root

base='https://hch-stack.github.io/GeoTeachAI/'
parts={'taiwan':'tw_ranges tw_rivers plain basin hill shore','world':'landforms plates river lake strait canal currents wind climate','charts':'monthly profile zones potential'}
def edition():
    banks=read('banks')|read('practice')
    names={'taiwan':'臺灣','world':'世界','charts':'氣候圖與剖面'}
    def link(path,label):
        return f'<a href="{base+path}">{label}</a>'
    top="""<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GeoTeachAI｜組卷速查第六版</title><style>body{margin:2rem auto;padding:0 5%;max-width:48rem;background:#faf9f4;color:#213a31;font:17px/1.8 system-ui;overflow-wrap:anywhere}a{color:#075946}h2{font-size:1.2em}</style>"""
    top+=link('','首頁')+' ／ '+link('exam.html','開啟組卷')+' ／ '+link('workshop/assign.html','教師操作範例')
    top+='<h1>填圖組卷速查 · 第六版</h1><p>跨圖層讀圖練習已支援黑白甲乙卷，專用網址 https://hch-stack.github.io/GeoTeachAI/inquiry.html?topic=tw 。臺灣地形河川、地震與人口密度用 tw。世界緯度及自然環境搭配國家統計時，將 tw 換為可耕地 agriculture、製造業占 GDP industry、都市人口年成長率 population、港口貨櫃量 transport、貿易占 GDP trade。固定卷不加年級。請列出完整純文字網址，單獨的 stats.html 或 exam.html 無法產生跨圖層卷。</p>讀取不完整請改讀分頁　'+'　'.join(link('workshop/v6-'+k+'.html',v) for k,v in names.items())
    top+='<p>請回覆一條完整教師網址。'+link('exam.html?grade=7&amp;topics=plain:1,hill:1&amp;total=2&amp;pair=1&amp;disjoint=1&amp;pool=plain:west.east','範例')+'<br>'+base+'''exam.html?grade=7&amp;topics=plain:1,hill:1&amp;total=2&amp;pair=1&amp;disjoint=1&amp;pool=plain:west.east</p>
先核對 grade 小五至高三為 5–12，topics 僅列要考的主題與每卷題數（各 1–6 且不超過候選），total 為每卷合計。省略 course。甲乙卷 pair=1，單卷 pair=0。單一題點或一題仍須遵守指定卷別。若甲乙卷題點不得重複，另加 disjoint=1，各主題需至少雙倍候選。不足請說明，勿改卷別。限定範圍必須加 pool，主題間用逗號，代碼間用半形句點。預設黑白，彩色 style=color。入門、標準、挑戰 level=easy、normal、hard。請確認年級、題數、卷別、題點全部相符再回覆。若無法執行 Python，請老師開啟網址製卷。'''
    top+='<h2>同列可合併，跨列請分卷</h2>'
    for c in read('courses'):
        top+=f'<div>{min(c["grades"])}–{max(c["grades"])} 年級　'+' '.join(c['topics'])+'</div>'
    blocks={}
    for group,keys in parts.items():
        block=''
        for k in keys.split():
            b=banks[k]
            block+=f'<h2>{b["title"]} {k} · {len(b["items"])}</h2>'
            for i,d in b['items'].items():
                hint=d['source'] if k=='climate' else str(d['ll']) if k in ('zones','potential','wind') else ''
                block+=escape(d['name']+hint)+'='+i+'　'
        blocks[group]=block
    assert set(' '.join(parts.values()).split())==set(banks)
    return {'v6'+suffix+'.html':top+body+'<p>第六版結尾 · '+str(sum(len(b['items']) for b in banks.values()))+' 個題點（全庫）</p></html>\n' for suffix,body in [('', ''.join(blocks.values())),*(('-'+k,v) for k,v in blocks.items())]}

if __name__=='__main__':
    for path,text in edition().items():(root/path).write_text(text)
