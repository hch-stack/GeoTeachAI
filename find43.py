"""Short, script-free paths to existing HTML tables and map settings."""
from html import escape
from pathlib import Path
from collections import defaultdict
from teaching_guide import SITE, load
from routes41 import WORLD, LABELS

ROOT = SITE + 'shelf/'


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def page(slug, title, lead, parts):
    back = link(SITE, 'GeoTeachAI')
    if slug != 'find':
        back += '　/　' + link(ROOT+'find.html', '圖表速查')
    content = '\n'.join(parts)
    Path(f'shelf/{slug}.html').write_text(f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}｜GeoTeachAI</title><link rel="stylesheet" href="find.css">
<main><nav>{back}</nav><h1>{escape(title)}</h1><p>{lead}</p>
{content}
<footer>{link(SITE+'digest/', '全庫資料')}　{link(ROOT+'routes.txt', '純文字版')}　{link(ROOT+'index.json', 'JSON')}</footer></main></html>
''', encoding='utf-8')


def section(title, links):
    return '<section><h2>'+escape(title)+'</h2><div>'+' '.join(links)+'</div></section>'


def publish(cards, counties, outlines, stock):
    options = {r['id']:r for r in load('shelf/alternatives.json')['items']}

    def topics(*keys):
        rows = []
        for key in keys:
            item = options[key]
            urls = [link(item['url'], item['title'])]
            for field,label in [('svg','彩色圖'), ('bw','黑白圖')]:
                if item.get(field):
                    urls.append(link(item[field], label))
            rows.append('<article>'+' '.join(urls)+'<p>'+escape(item['use']+item['limit'])+'</p></article>')
            for fig in item.get('figures', []):
                rows.append(section(fig['place']+'｜'+item['title'],
                                    [link(fig['svg'],'彩色圖'),link(fig['bw'],'黑白圖')]))
        return rows

    years = sorted((k[3:] for k in cards if k.startswith('AGE') and k[3:].isdigit() and 'TWA'+k[3:] in cards), reverse=True)
    from direct45 import metrics
    metrics(years,counties,page,section,link)
    page('find', '圖表速查', '依問題查原值與出處，核對年份、範圍、單位與分母。請保留完整製圖網址。未核對原表要註明，缺值不當零，替代圖請說明差異。', [
        section('先選資料，再選圖', [link(SITE+'quick/catalog.html','全庫按主題找'),link(SITE+'quick/world.html','各國統計'),
            link(SITE+'quick/start.txt','AI 選圖指引'),link(SITE+'quick/catalog.json','分層 JSON')]),
        '<p>比較地區總量看符號大小，占比看分層設色，時間變化看折線。只有來源就先查原站。請依各卡選圖說明，選用符合條件的完整連結。</p>',
        section('臺灣鄉鎮市區｜高齡、扶養比、人口、出生與死亡登記、遷移',
                [link(ROOT+'local-'+y+'.html', y) for y in years]),
        '<p>先選年份，再選指標看各縣市最高、最低的鄉鎮，或選縣市看全部數值。請直接使用「只畫」連結，保留完整網址。出生登記數不能當出生率。</p>',
        section('世界人口與經濟', [link(SITE+'quick/methods.html','依圖表類型找指標'),link(ROOT+'world.html','各國分布圖｜人口密度、人均 GDP 等'),
            link(ROOT+'countries.html','單一國家歷年趨勢｜高齡、都市化等'),
            link(SITE+'comparedata/population.html','各國人口比較'),link(SITE+'digest/WB-SP.POP.TOTL.html','各國逐年總人口與來源')]),
        section('空白地圖與地形', [link(ROOT+'blank.html','各國、臺灣鄉鎮無字底圖'),
            link(options['vietnam']['url'],'越南省界與新版行政區'),
            link(ROOT+'physical.html','等高線、板塊與震央、地形剖面、北回歸線'),
            link(SITE+'nature46/','地形剖面、氣候與板塊讀圖練習'),link(SITE+'gis/index.html','標準座標與圖層')]),
        section('氣候與河川', [link(SITE+'quick/cities.html','依城市查逐月原值與製圖'),link(ROOT+'climate.html','城市月均溫與降水圖'),
            link(SITE+'atlas45/','雙城氣候比較｜彩色、黑白與練習圖'),
            link(ROOT+'regional.html','非洲氣候、澳洲與臺灣降雨、尼羅河')]),
        section('臺灣農業', [link(SITE+'quick/farm.html','10 種作物｜各縣市與鄉鎮最高值、原表及製圖'),link(ROOT+'farm.html','香蕉、鳳梨、落花生、茶葉原表與圖'),
            link(ROOT+'crops.html','稻米等作物縣市分布圖')]),
        section('其他主題', [link(SITE+'lessons/','課綱、資料及教學活動'),link(SITE+'stock41/index.html','現成圖表'),link(SITE+'official/start.html','官方原表查證'),
             link(SITE+'maps/','統計地圖'),link(SITE+'digest/','全部主題與資料列'),link(SITE+'outlines/start.txt','空白圖圖資')])
    ])
    for y in years:
        page('local-'+y, y+' 年各縣市人口與遷移', '選縣市看鄉鎮市區數值、戶政司來源與十二種製圖連結。高齡占比分母為年底人口，出生與死亡按登記年計。', [
            section('依指標查各縣市內的鄉鎮高低值與製圖', [link(ROOT+'range-'+y+'-'+key+'.html',label) for key,label in LABELS.items()]),
            section('各縣市', [link(SITE+f'explore/{y}-{name}.html',name) for name in counties]),
            *topics('birth-rate','age')])
    page('regional','區域氣候與河川','點選圖名查圖源、範圍與資料處理方式。',topics('africa','australia','australia2024','taiwan','nile'))
    page('physical','地形、板塊與定位','請核對剖面方向、圖幅與取樣條件。',[
        link(SITE+'nature46/','自然地理剖面與樣線圖'),*topics('plates','andes','tropic','contour'),link(SITE+'digest/NAT116.html','安地斯剖面數值及圖源'),
        section('玉山等高線｜'+outlines['yushan']['credit'],[link(outlines['yushan']['page'],'調整製圖'),link(outlines['yushan']['geojson'],'等高線圖資')])])
    page('farm','農糧署縣市原表與圖','點選圖名看數值、原表網址和單位。原表未列縣市不補零。',topics('banana','pineapple','tea','peanut'))
    world = []
    for code, label in WORLD.items():
        key = 'WB-'+code
        c = cards.get(key)
        if c and c.get('charts'):
            year = max(c['charts'])
            world.append(section(label,[link(c['charts'][year],year+' 製圖'),link(SITE+'digest/'+key+'.html','各年數值與製圖'),link(c['source'],'世界銀行')]))
        elif c:
            world.append(section(label+'｜選年資料，無預設分布圖',
                         [link(SITE+'digest/'+key+'.html','各年原值'),
                          link(c['source'],'世界銀行'),link(ROOT+'countries.html','另查各國逐年趨勢')]))
    page('world','各國分布圖','年份為本站收錄的製圖年份。先查該年有值的經濟體，不能將缺值視為零。',world)
    profiles = sorted((c['name'],k) for k,c in cards.items() if c.get('group')=='profiles')
    page('countries','各國與地區歷年趨勢','點選經濟體查世界銀行逐年數值、原始來源與各指標折線圖。', [
        section('依名稱查找', [link(SITE+'digest/'+k+'.html',name) for name,k in profiles])])
    for slug,title,note in [('climate','城市氣候圖',options['station']['limit']+'原值為每日平均降水量（mm／日），圖上為估計月量（mm），跨圖請先確認縱軸刻度。'),('crops','臺灣作物縣市分布','核對作物、年度與統計欄名。收量和面積不能互換。')]:
        rows = [link(SITE+'stock41/index.html#'+('climate' if slug=='climate' else 'farm'),'圖表與處理說明')]
        if slug=='climate':
            rows.insert(0,link(SITE+'atlas45/','雙城比較圖｜另 24 組氣候資料與練習圖'))
        for r in stock:
            if r['id'].startswith('CL' if slug=='climate' else 'FARM'):
                rows.append(section(r['title'],[link(r['svg'],'彩色圖'), link(r['bw'],'黑白圖'),link(r['url'],'調整製圖'),link(SITE+'digest/'+r['id']+'.html','數值'),link(r['source'],'原始來源')]))
        page(slug,title,note,rows)
    kinds = defaultdict(list)
    for r in outlines.values():
        if r['kind'] in ('country','county','town','taiwan','region'):
            kinds[r['kind']].append(r)
    parts = topics('vietnam','adm1','tropic')
    for kind,label in [('taiwan','臺灣全圖'),('county','縣市'),('town','鄉鎮市區'),('country','國家與地區'),('region','世界區域')]:
        items=sorted(kinds[kind],key=lambda r:r['title'])
        parts.append('<h2>'+label+'</h2>')
        if kind == 'town':
            chunks = [[r for r in items if r['title'].startswith(name)] for name in counties]
        else:
            chunks = [items[i:i+30] for i in range(0,len(items),30)]
        for i,chunk in enumerate(chunks,1):
            slug = 'blank-'+kind+'-'+str(i)
            subtitle = counties[i-1] if kind == 'town' else '、'.join(r['title'] for r in chunk)
            parts.append('<p>'+link(ROOT+slug+'.html',subtitle)+'</p>')
            rows = []
            for r in chunk:
                links = [link(r['page']+'&title=0&grid=0','無字製圖'),link(r['svg'],'原圖')]
                if r.get('geojson'):
                    links.append(link(r['geojson'],'GeoJSON'))
                rows.append(section(r['title'],links)+'<p>'+escape(r['credit'])+'</p>')
            page(slug,label+'無字底圖','無字製圖已關閉圖名與經緯線。原圖可能含標示。',rows)
    page('blank','各地無字底圖','依地名選圖，國家輪廓不含省界。先核對圖源與界線版本。',parts)
