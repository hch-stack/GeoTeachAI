"""Topic routes for Taiwan agriculture. External forms are not static observations."""
from html import escape
from discovery import LABELS

RULES = [
    '民國年加 1911 為西元年。分清縣市與鄉鎮、作物代碼、期作及單位。稻作的全年選項和一般作物代碼不同。',
    'form 請先開 links[0] 查看選項。example 為實測範例，不是官方承諾的 API。只在題意相符時使用。以表單編碼傳送 params，保留前導零和空值，讀回 HTML 並核對表頭及原站註記。',
    '無法送出表單時，請老師開啟查詢頁，選條件後按「下載」，再將結果交給 AI。不得從範例猜數字。查不到的鄉鎮不可補零。',
    '合計與明細不可重複加總。分清種植、收穫、結實面積及每公頃收量。稻穀和糙米是不同口徑。價格、批發量與產地產量分開比較。',
    '臺南白河三個圖層的 ZIP 含 shp、shx、dbf，未見 prj。沒有核實坐標參考系統前，不可自行指定投影或計算面積。'
]
WARNING = ('民國 114 年一期作稉稻，雲林縣無收穫面積在鄉鎮表合計為 4.00 公頃，縣市表為 5.07 公頃。'
           '縣市查詢與規模排名的全臺收穫面積合計也相差 0.02 公頃。原因未確認，引用時註明報表，勿混用。')
GROUPS = [
    ('先用本站表格試算','C111 C43 C45 C54 C76 C77'),
    ('找作物產地、面積與產量','AG200 AG300 AG301 AG302 AG303 AG304 AG305 AG306 AG307 AG308 AG309 AG310'),
    ('查稻作與期作差異','AG311 AG312 AG313 AG314 AG315 AG316 C23'),
    ('比較地方農業與農牧普查','AG403 AG409 AG410 AG411 AG412 AG416 AG417 AG419 AG420 AG421 AG426 AG427 AG428 C44 C64 C80'),
    ('看白河作物分布','AG423 AG424 AG425'),
    ('查預測、災害救助或批發行情','AG318 AG319 AG320')
]


def publish(cards,site,dump):
    sections=[]
    body='<div class="narrow"><h1>臺灣農業資料</h1><p><a href="crops.html">2025 八種作物地圖與 AI 資料包</a></p><p>想知道哪裡種得多？選「種植面積」。想知道收成多少？選「產量」。比較生產效率時，再查每公頃收量。</p>'
    body+='<section class="panel"><h2>試查雲林各鄉鎮的一期稻作</h2><p>① 開啟<a href="'+cards['AG311']['links'][0]+'">鄉鎮稻作查詢</a>　② 選 114 年、一期作、稉稻、雲林縣　③ 按「送出」看結果，或按「下載」交給 AI。</p>'
    body+='<p><strong>引用前請注意</strong>　'+WARNING+'</p></section>'
    body+='<p><a href="'+cards['AG200']['links'][0]+'">農糧署農情報告資源網 ↗</a>　<a href="api/agriculture.json">給 AI 的農業目錄</a></p>'
    for name,ids in GROUPS:
        items=[]
        body+='<details class="panel"><summary>'+name+'</summary>'
        for k in ids.split():
            d=cards[k]
            row={f:d[f] for f in ('id','title','provider','links','checked','limit','terms','format','example','period') if f in d}
            row.update(kind=d.get('kind',d['access']),card=d['url'])
            href='data/'+k+'.html'
            if row['kind']=='csv':
                row['packet']=site+'api/tables/'+k+'.json'
                href='handoff.html?table='+k
            items.append(row)
            body+='<p><span class="tag">'+LABELS[row['kind']]+'</span> <a href="'+href+'">'+escape(d['title'])+'</a>'
            if 'example' in d:
                body+='<br><small>試查 '+escape(d['example']['label'])+' · <a href="'+escape(d['links'][0])+'">開啟查詢</a></small>'
            body+='</p>'
        body+='</details>'
        sections.append(dict(task=name,items=items))
    dump('api/agriculture.json',dict(crops=site+"api/crops.json",rules=RULES,warning=WARNING,groups=sections))
    return body+'<h2>如何核對資料</h2><p>'+RULES[0]+'</p><p>'+RULES[3]+'</p><p>'+RULES[4]+'</p></div>'
