"""Verified alternatives for tables without a matching statistical basemap."""
from html import escape
from studio_catalog import link, page, read

GROUPS = {
    '觀測點與自然環境':{
        'A3701':('比較高溫及強降水日數的年際變化。','僅臺北附近一個 ERA5 格點，不代表測站或全臺分布。'),
        'G-GE5106':('追蹤每年一月去季節化二氧化碳濃度。','單站序列曾由其他站接續，不能推估全球空間分布或年均值。'),
        'G-NT04':('比較四站在共同採樣日的總懸浮微粒。','缺相符的採樣位置。不是連續每日量測，亦非 PM2.5。'),
        'C21':('逐庫比較農業、生活與工業用水占比。','缺水庫座標與供水範圍。表內分區不能代表水庫位置，資料未涵蓋所有水庫。'),
        'C47':('比較登載功能項數，回原表辨識功能。','缺水庫座標，功能項數也不能說明蓄水量。'),
        'Q04':('用散布圖比較河長和流域面積。','雖有同名流域，但缺共同代碼和觀測年份。流域面不能當河道線，已排除同名鹽水溪紀錄。'),
        'N10':('依十度網格辨認東西經與南北緯。','能畫經緯網示意圖。角度欄代表線，不是地名點或區域統計。')
    },
    '臺灣地方與產業':{
        'C06':('逐月比較觀光據點人次，觀察旺淡季。','缺據點座標，各處計數方式可能不同，人次可重複。'),
        'C45':('依來源比較臺北市蔬菜交易量。','其他含多個來源地，不得指派給單一縣市。'),
        'C46':('依來源比較臺北市水果交易量。','其他須保留在占比分母中，不能當作缺值。'),
        'C55':('分開比較臺中市公車月運量和核定路線數。','缺路線及站點幾何。核定路線數不等於班次。'),
        'C56':('比較同月七港吞吐量，以公噸計。','缺相符港址，不能把港口總量分配至所在縣市。'),
        'C57':('比較同月七港貨櫃裝卸量。','缺相符港址。TEU 為二十呎標準貨櫃單位，不能與公噸相加。'),
        'C58':('比較各風景區全區推估人次。','缺對應風景區界線。國際人次包含在全區數字中。'),
        'T04':('追蹤臺北市登記工廠廠地面積。','只有全市總數，缺工廠位置。廠地與廠房面積不同。'),
        'T3802':('在同一都市計畫內比較不同分區面積。','缺各計畫分區圖。行政區界不能代替分區界，計畫用途不代表現況。'),
        'T3803':('比較臺北市歷年年底工廠登記家數。','只有全市統計，缺廠址。制度變化可能影響家數。')
    },
    '單一經濟體的時間序列':{
        'RG02':('比較中國粗出生率與粗死亡率，同年相減可得自然增加率。','缺省級資料，不能推估省際差異。自然增加未計入遷移。'),
        'RG03':('比較中國都市人口占比與百萬以上城市人口占總人口比例。','僅全國序列，不能據此標出單一城市人口。'),
        'RG04':('比較中國製造業及服務業附加價值占 GDP 比例的變化。','缺省級統計。兩項占比不等於產值，也不涵蓋所有產業。'),
        'RG05':('比較中國商品與服務進出口各占 GDP 比例。','缺貿易夥伴及流向資料，不能繪雙邊流量圖。'),
        'RG32':('比較俄羅斯礦產租與石油租占 GDP 的比重。','缺地方統計，不能推估礦床位置、儲量或開採量。'),
        'RG34':('比較美國都市化與百萬以上城市人口占全體人口的變化。','僅全國序列，不含各州或各城市統計。'),
        'RG35':('比較美國服務業及製造業附加價值占 GDP 比例的變化。','缺州別統計，占比不能取代各州就業人數。')
    }
}
KINDS={'line':'折線圖','bar':'長條圖','scatter':'散布圖','coordinates':'經緯網'}

def publish():
    catalog=read('studio/catalog')
    outstanding={k for k,r in catalog.items() if r['status']=='csv'}
    covered={k for group in GROUPS.values() for k in group}
    if outstanding-covered:
        raise ValueError('以下資料卡仍需逐張審查 '+str(sorted(outstanding-covered)))
    body=(f'<p>這 {len(outstanding)} 張表可做試算或繪製圖表，仍缺適合的地理範圍、位置或比較對象。'
          '請直接使用下列圖表連結，勿自行拼湊統計地圖網址。資料卡列有下載檔、來源及限制。</p>')
    for category,group in GROUPS.items():
        active={k:pair for k,pair in group.items() if k in outstanding}
        if not active:continue
        body+='<h2>'+category+'</h2>'
        for k,(use,gap) in active.items():
            card=catalog[k]
            # Large multi-chart cards show one named example. Never imply it covers all rows.
            choices=read('api/'+k+'-links')
            examples=choices[:2] if k.startswith('RG') or k=='A3701' else choices[:1]
            body+='<section id="'+k+'"><strong>'+escape(k+' · '+card['title'])+'</strong>'
            body+='<small>'+escape(card['period'])+' · '+link(card['card'],'完整資料卡')+' · '+link(card['sources'][0],'原始來源')+'</small>'
            body+='<p>'+escape(use+gap)+'</p>'
            for entry in examples:
                assert entry['params']['id']==k and not entry['geo']
                body+=link(entry['url'],KINDS[entry['params']['chart']]+' · '+entry['title'])+'<br>'
            body+='</section>'
    page('gaps.html','資料適合怎麼呈現？',body)

if __name__=='__main__':
    publish()
