"""Self-contained administrative boundaries and observations for offline Python."""
from html import escape
from pathlib import Path
import json

PROMPT = ('請實際執行 Python 讀取附件，畫出 2025 年香蕉收量比例圓地圖。用 districts 的 rings 畫行政界，'
          '在 center 畫圓，面積正比於 values["601"]["production_kg"]。北朝上、等比例。'
          '未列用灰色，零值另標。核對筆數，列前三名、單位、來源和限制。在對話顯示地圖並提供 PNG。'
          '若無法執行，請提供 series 中對應的 production_kg 網址，不要猜數字。')


def publish(cards,tables,routes,site,dump):
    common=dict(period='2025 年全年作',credit='農業部農糧署農情報告資源網，GeoTeachAI 整理',
                boundary='內政部地政司 2025-10-31 村里界合併簡化 https://data.gov.tw/dataset/130549',
                terms='政府資料開放授權條款第1版 https://data.gov.tw/license',
                audit=site+'api/crop-audit.json',
                usage='依 series 代碼取 districts[].values[代碼]。null 為未列，勿補零。area_ha 種植面積（公頃），production_kg 收量（公斤），稻作為稻穀。不可跨尺度加總。優先執行 Python，否則提供對應的 maps 網址。')
    body='<div class="narrow"><h1>臺灣農業核心資料庫</h1><p>2025 年全年作 · 八種作物。芒果與玉米各分兩類。圓越大，數值越高。灰色代表報表未列。</p>'
    body+='<h2>直接畫圖</h2><p>選作物，再選縣市或鄉鎮。點指標即可用瀏覽器執行 Python，完成後可下載地圖。</p>'
    packages={}
    downloads=[]
    groups={}
    for scale,label in [('county','縣市'),('town','鄉鎮市區')]:
        path='api/crops-'+scale+'.json'
        shapes=json.loads(Path('geo/'+scale+'.json').read_text())
        districts={c:dict(code=c,name=n,center=[x,-y],rings=[[[a,-b] for a,b in ring] for ring in rings],values={})
                   for c,n,(x,y),rings in shapes}
        series={}
        for k,d in cards.items():
            crop=d.get('crop')
            if not crop or crop['scale']!=scale:continue
            code=crop['code']
            maps={('area_ha' if r['meta']['column']==2 else 'production_kg'):r['url']
                  for r in routes if r['params']['id']==k}
            series[code]=dict(**crop,card=k,count=len(tables[k]),source=d['links'],limit=d['limit'],csv=d['csv'],maps=maps)
            for district in districts.values():district['values'][code]=None
            for name,c,area,kg in tables[k]:
                district=districts[c]
                assert district['name']==name and district['values'][code] is None
                district['values'][code]=dict(area_ha=float(area),production_kg=int(kg))
            groups.setdefault(crop['name'],[]).append(
                f'<p>{label} · {len(tables[k])} 筆　<a href="{escape(maps["area_ha"])}">種植面積</a>　'
                f'<a href="{escape(maps["production_kg"])}">{"稻穀總產量" if code=="RICE" else "收量"}</a>　'
                f'<a download href="samples/{k}.csv">下載 CSV</a>　<a href="data/{k}.html">查來源</a></p>')
        packages[scale]=dict(url=site+path,series=series)
        dump(path,dict(**common,scale=scale,series=series,districts=list(districts.values()),
                       geometry='TWD97 TM2 121，公尺，x 東 y 北，等比例。rings 用奇偶填色。臺灣主圖可取 x=-50000..370000、y=2400000..2930000，註明略去遠離島。center 是代表點，不是農田位置。'))
        downloads.append(f'<a href="{path}" download>下載{label}包（含界線）</a>')
    dump('api/crops.json',dict(**common,packages=packages))
    body+='<p><a href="#chat">想在 ChatGPT 畫圖？下載含界線資料包 ↓</a></p>'
    for name,links in groups.items():
        body+='<details class="panel"><summary>'+name+'</summary>'+''.join(links)+'</details>'
    return body+('<h2 id="chat">在 ChatGPT 畫圖</h2><p>'+'　'.join(downloads)+'</p>'
        '<p>下載一份，在 ChatGPT 按「＋」上傳，再貼上下列文字。若無法上傳或執行 Python，請用上方的作物選單。</p>'
        '<blockquote>'+escape(PROMPT)+'</blockquote><h2>怎麼查證？</h2>'
        '<p>農糧署農情報告資源網，民國 114 年全年作。稻米合計六類稻作，使用稻穀重量。全年種植面積可能重複計作。圓心僅代表行政區。</p>'
        '<p>同一機關不同查詢有 12 筆鄉鎮收量相差 1 至 4 公斤，保留主表數值。合計也可能與逐列加總不同。'
        '<a href="api/crop-audit.json">查看逐筆差異</a> · <a href="api/crops.json">AI 目錄</a></p>'
        '<p><a href="https://data.gov.tw/dataset/7302">農情調查</a> · <a href="https://data.gov.tw/dataset/174507">糧情調查</a> · '
        '<a href="https://data.gov.tw/dataset/130549">內政部地政司村里界，合併簡化</a> · '
        '<a href="https://data.gov.tw/license">政府資料開放授權條款第 1 版</a>。引用請保留機關、年期及 GeoTeachAI 整理說明。</p></div>')
