"""Build allowlisted links from reviewed charts, retaining each source's units."""
import json
from pathlib import Path
from urllib.parse import quote

REGIONS={'asia':'亞洲','africa':'非洲','europe':'歐洲','north':'北美洲','south':'南美洲','oceania':'大洋洲'}
TERRAIN={'taiwan':('臺灣周邊',[119,21,123,26]),'himalaya':('喜馬拉雅山區',[74,24,98,38]),
         'andes':('安地斯山中段',[-82,-27,-62,-8]),'eastafrica':('東非',[28,-12,48,14]),
         'alps':('阿爾卑斯山區',[4,43,17,49]),'japan':('日本周邊',[128,30,146,46])}
def publish(charts,site,dump):
    groups=json.loads(Path('geo/continents.json').read_text())
    links={}
    def add(code,kind,area,**params):
        name='-'.join([card,year,code,kind,area])
        assert name not in links,name
        links[name]=dict(id=card,year=year,title=title,kind=kind,area=area,source=source,credit=r['credit'] if card!='ETOPO' else 'NOAA NCEI ETOPO 2022 · EGM2008 · 15 角分抽樣',
                         url=site+'stats.html?map='+quote(name),**params)
    for r in charts:
        p=r['params']
        card=p['id']
        if not r['geo'] or p['chart'] not in ('map','symbol') or p.get('method')=='fixed':continue
        year=p['year']
        source=site+'data/'+card+'.html'
        title=r['title'].split(' · 分位數')[0]
        meta=r.get('meta') or {}
        if r['geo']=='world':
            unit=meta.get('unit','%')
            rows=json.loads(Path('api/'+card+'.json').read_text())
            for area in ['world',*REGIONS]:
                if area!='world' and sum(groups.get(row[1])==REGIONS[area] for row in rows)<2:continue
                add('value','shade',area,geo='world',region=REGIONS.get(area),unit=unit)
            continue
        geo='town' if card=='C49' else r['geo']
        county='臺中市' if card=='C49' else p.get('county')
        if meta.get('lesson')=='density':
            metric='density'
            unit='人／平方公里'
        elif meta.get('crop'):
            metric='area' if meta['column']==2 else 'yield'
            unit=meta['crop_unit']
        else:
            metric=p.get('metric','rate')
            unit='%' if metric=='rate' else '人'
        for kind in (['shade'] if metric in ('density','rate') else ['symbol','dot']):
            add(metric,kind,county or geo,geo=geo,county=county,metric=metric,
                column=meta.get('column'),unit=unit,limit=meta.get('limit',''))
    card,year='G-WB5104','2022'
    title='長期平均年降水量（毫米／年，2022 資料欄）'
    source=site+'rain.html'
    r={'credit':'World Bank WDI · FAOSTAT · AG.LND.PRCP.MM · CC BY 4.0 · 節錄，非 2022 單年實測'}
    for area in ['world',*REGIONS]:
        add('value','shade',area,geo='world',region=REGIONS.get(area),unit='毫米／年',
            limit='國家長期平均，非測站或單年雨量。世界銀行未在此欄提供各國平均期間。')
    card='ETOPO'
    year='2022'
    source=site+'spatial/atlas.json'
    for area,(label,box) in TERRAIN.items():
        title=label+'｜地表高程與海深（公尺）'
        add('height','contour',area,box=box,unit='公尺')
    kinds={'shade':'分層設色圖','symbol':'分級符號圖','dot':'點子圖','contour':'等值線圖'}
    groups={}
    Path("api/stat-maps").mkdir(exist_ok=True)
    for name,item in links.items():
        groups.setdefault(item['id'],{})[name]=item
    directory={}
    for key,items in groups.items():
        path='api/stat-maps/'+key+'.json'
        dump(path,items)
        directory[key]=dict(example=next(iter(items.values()))['title'],kinds=sorted({i['kind'] for i in items.values()}),links=site+path)
    dump('api/stat-maps.json',dict(instructions='依卡號讀 links，核對 title、year、area、unit，原樣回傳 url。找不到對應組合請說明限制。點位為示意，等值線只供區域判讀。',kinds=kinds,
         areas=dict(world='全球',county='臺灣縣市',town='臺灣鄉鎮市區',**REGIONS),cards=directory))
    dump('api/stat-all.json',links)
    return {k:next(iter(v.values()))['url'] for k,v in groups.items()}
