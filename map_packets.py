"""Build small standalone map inputs from the same snapshots as the Python studio."""
import json
from pathlib import Path
from hashlib import sha256


def publish(cards, tables, routes, site, dump):
    folder = Path('api/maps')
    folder.mkdir(exist_ok=True)
    catalog = []
    for route in routes:
        geo = route['geo']
        if not geo:
            continue
        params = route['params']
        key = params['id']
        card = cards[key]
        rows = tables[key]
        boundary = 'districts.json' if geo == 'districts' else 'geo/'+geo+'.json'
        shapes = json.loads(Path(boundary).read_text())
        unmatched = []
        if 'crop' in card:
            rule = '按代碼及全名配對，圓面積代表第%d欄%s。灰色未列，不得填零。' % (route['meta']['column']+1,params['metric'])
            assert {(r[1],r[0]) for r in rows} <= {(s[0],s[1]) for s in shapes}
        elif params['chart'] == 'points':
            rule = '依震央經緯度定位，每列一事件，非全部地震。'
        elif geo == 'world':
            rule = '用經濟體代碼對應底圖代碼，取第 4 欄。未配對者保留在表中，不畫入地圖。'
            assert all(r[2] == params['year'] for r in rows)
            assert len({r[1] for r in rows}) == len(rows)
            unmatched = sorted({r[1] for r in rows} - {s[0] for s in shapes})
        elif route['meta'] and route['meta'].get('lesson') == 'density':
            rule = '依行政區全名配對，第 4 欄為每平方公里人口。'
        else:
            assert key in ('C08','C41','C42','C49')
            rows = [r for r in rows if r[1] == params['year'] and r[0].startswith(params.get('county',''))]
            assert rows and len(rows) == len({r[0] for r in rows})
            rule = '依行政區全名配對。'
            if key == 'C08' and geo == 'county':
                rule = '先按地名前三字分縣市，加總總人口與高齡人口，再配對縣市。'
            if params['chart'] == 'map':
                rule += '末欄高齡人口 ÷ 第 3 欄總人口 × 100%，排名前不四捨五入。'
            else:
                rule += '符號面積代表' + ('末欄高齡人口。' if params['metric']=='age65' else '第 3 欄總人口。')
        if geo != 'world' and 'crop' not in card:
            names = set(shapes) if geo == 'districts' else {s[1] for s in shapes}
            names = {name for name in names if name.startswith(params.get('county',''))}
            assert names == {r[0][:3] if geo=='county' else r[0] for r in rows}
        slug = key+'-'+sha256(route['url'].encode()).hexdigest()[:10]
        path = folder/(slug+'.json')
        catalog.append(dict(id=key,title=route['title'],geo=geo,kind=params['chart'],packet=site+str(path)))
        packet = dict(ready=card['ready'],card=key,source=card['links'],csv=card['csv'],period=card['period'],
                      unit=card['unit'],limit=card['limit'],terms=card['terms'],rule=rule,
                      boundary=site+boundary,unmatched=unmatched,route=route,
                      count=len(rows),fields=card['fields'],rows=rows)
        dump(path,packet)
    assert len(catalog)==len({m['packet'] for m in catalog})
    dump('api/maps.json',dict(
        ready=site+'api/ready.json',guide='按地區、指標、年與圖種選 packet。讀取後核對 fields、count 與 rows。灰色不代表零，勿虛構未配對地區。無法執行 Python 就原樣提供 route.url。',
        python=site+'chart.py',
        usage='Python 標準函式庫。先審閱 chart.py，再以 json.loads(chart.render(packet["route"], "", boundary_json, packet["rows"])) 取得 [SVG, 說明, 表格]。boundary_json 為 boundary 網址的 JSON 內容，使用繪圖座標，非 GeoJSON。只有網址不代表已取得數據。',
        maps=catalog))
