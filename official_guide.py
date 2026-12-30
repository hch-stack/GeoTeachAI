"""Publish small, static AI and teacher entry points from audited series."""
import json
from html import escape
from pathlib import Path
from urllib.parse import urlencode
BASE='https://hch-stack.github.io/GeoTeachAI/'
ROOT=Path('official')

def publish():
    sources=json.loads((ROOT/'sources.json').read_text())
    def name(r):
        return r['year']+'年'+('全球' if r['scope']=='world' else '臺灣縣市')+r['title']
    def url(r,other=None):
        params={'官方':name(r)}
        if other:params['比較']=name(other)
        return BASE+'?'+urlencode(params)+'#map'
    decision=dict(
        rules=['先核對地區、行政層級、年份、期間定義、指標、分母、單位、圖法及圖層。條件不明先追問。',
               '條件完全一致才用內建製圖網址。要求原值或比較時優先用下列已核對的 CSV。不可替換年份或以長期平均當單年觀測。',
               '無精確配對時由資料卡的 sources 查官方原表。讀取欄位、授權和原值後才轉 CSV。無法核對只附來源並說明缺項。',
               '跨年限同指標，百分比相減為百分點。同年不同指標只並列共同地區，地圖呈現第一項。相同上游不算獨立驗證。'],
        selector=BASE+'official/choose.py',built_in=BASE+'studio/zh.html',map_index=BASE+'studio/maps.json',source_index=BASE+'studio/catalog.json',
        official=BASE+'official/sources.json',convert=BASE+'official/convert.py',upload=BASE+'?custom=1#map',
        names=BASE+'geo/world-tw.json',series={})
    parts=[]
    for key,r in sorted(sources.items(),key=lambda x:(x[1]['title'],-int(x[1]['year']))):
        choices={}
        links=[]
        for k,b in sources.items():
            if k in r['same_indicator'] and r['year']>b['year']:
                label='減 '+b['year']+' 年'
            elif k in r['same_year']:
                label='並列'+b['title']
            else:continue
            choices[name(b)]=url(r,b)
            links.append('<a href="'+escape(url(r,b))+'">'+label+'</a>')
        decision['series'][name(r)]={'key':key,'csv':r['csv'],'source':r['source'],'map':url(r),'compare':choices}
        parts.append('<article><strong>'+name(r)+'</strong><br><a href="'+url(r)+'">直接製圖</a> · <a download href="'+key+'.csv">下載 '+str(r['rows'])+' 筆</a> · <a href="'+escape(r['source'])+'">'+r['agency']+'</a><br>'+escape(r['limit'])+('<br>'+' · '.join(links) if links else '')+'</article>')
    (ROOT/'route.json').write_text(json.dumps(decision,ensure_ascii=False,separators=(',',':'))+'\n')
    p=ROOT/'index.html'
    body=p.read_text()
    p.write_text(body[:body.index('<!-- series -->')]+ '<!-- series -->\n'+'\n'.join(parts)+'\n'+body[body.index('<!-- endseries -->'):])

if __name__=='__main__':publish()
