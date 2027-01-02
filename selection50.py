"""Script-free selection contracts. Never construct a chart URL from a title."""
from source_policy import POLICY
from pathlib import Path
import lite_cards

from library_contract import facts, registration_months
from catalog47 import plot_label
from teaching_guide import SITE, load, save

ROOT=SITE+'quick/'
OUT=Path('quick/draw')
HOW='labels、routes 同鍵。缺值不補零。'
TYPES={
    'line':('折線圖','看同一地區隨時間的變化，先核對量尺與缺年。'),
    'map':('分層設色圖','以同一分母定義比較空間分布，跨圖比較要使用相同級距。'),
    'fixed':('分層設色圖（固定級距）','核對分母和級距，才可跨區或跨年比色。'),
    'quantile':('分層設色圖（分位數）','看同圖內相對位置。不同圖的同一顏色未必代表同一數值。'),
    'signed':('正負分層設色圖','以零為分界看總量差額，受人口基數影響，不能當成比率。另製圖可用符號大小表示絕對量，以形狀或顏色表示正負。'),
    'symbol':('分級符號圖','比較總量，符號表示級距。代表點不等於實際分布。'),
    'proportional':('比例符號圖','圓面積與總量成正比。圓心只代表行政區，不是田地或住址。'),
    'bar':('長條圖','比較同單位的類別或地區，確認是否僅列部分名次。'),
    'scatter':('散布圖','比較兩項指標的關聯，核對共同樣本，相關不能證明因果。'),
    'climate':('氣候圖','對照同一地點的逐月氣溫與降水，注意左右軸與資料期間。'),
    'extremes':('降水與高低溫圖','線為平均日最高與最低溫，柱為月降水量，不是月均溫。'),
    'wet_days':('逐月雨日折線圖','比較降水達 1 毫米的日數，雨日多不代表降水總量高。'),
    'temperature':('逐月均溫折線圖','讀同一測站的季節變化。沒有降水資料，不能當成完整氣候圖。'),
    'compare':('兩期均溫比較圖','限同站同月比較兩個常年期，不能推論逐年變動或成因。'),
    'profile':('地形剖面圖','沿取樣線讀高程與距離，不是整區的等高線或最高點。'),
    'points':('震央分布圖','標示已收錄的地震事件，顯著事件樣本不能代表發生頻率。'),
    'radius':('震央環域圖','依指定事件及半徑篩選，距離不能代表震度、風險或災損。'),
    'coordinates':('位置分布圖','標示有座標的樣點，不推論樣本以外的分布。')
}
CASES={
    'CASE-RELIEF':'可依剖面比較取樣點高差，不能推論全區起伏。',
    'CASE-GLACIER':'可分別比較冰川面積與數量，勿混用單位。',
    'CASE-PERIOD':'可比較地質年代歷時，注意由老到新的時間方向。',
    'CASE-FAITH':'先說明分母，未填答不能併入無宗教。',
    'CASE-RIVER':'可比較河段長與端點距離，不能推算流速。',
    'CASE-HERD':'先查市列與區列差額，不得自行分攤或套圖。'
}

def family(group,slot):
    if group in ('profiles','regions'):return 'line'
    if group in ('ages','annual','taiwan'):
        if slot in ('net_moves','natural_change'):return 'signed'
        if slot in ('density','dependency_ratio'):return 'quantile'
        if slot=='senior_pct':return 'fixed'
        if slot in ('births','deaths','move_in','move_out','age65','age0_14','age15_64','population'):return 'symbol'
    return {('nature','line'):'profile',('climate','line'):'temperature',
            ('baseline','line'):'temperature',('baseline','compare'):'compare',
            ('weather','climate'):'extremes',('weatherplus','climate'):'extremes',
            ('weather','wet_days'):'wet_days',('weatherplus','wet_days'):'wet_days'}[group,slot]

def chunk(menu):
    # Keep every legacy route, but expose a short list before long series.
    keys=list(menu['routes'])
    if len(keys)<=16:return {}
    root=Path('quick/parts')
    root.mkdir(exist_ok=True)
    parts=[]
    for i in range(0,len(keys),12):
        ks=keys[i:i+12]
        file=root/(menu['id']+'-'+str(i//12+1)+'.json')
        subset={f:{k:menu[f][k] for k in ks} for f in ('labels','routes','types') if f in menu}
        save(file,dict(id=menu['id'],title=menu['title'],chart=menu['chart'],limit=menu['limit'],
                       menu=menu['menu'],source=menu['source'],csv=menu['csv'],**subset))
        part=dict(first=menu['labels'][ks[0]],last=menu['labels'][ks[-1]],index=SITE+str(file))
        if 'types' in menu:
            part['topics']=list(dict.fromkeys(menu['labels'][s].split('｜')[0] for s in ks))
            if menu['id']=='EQ01':part['topics']=[menu['labels'][s].split(' · ')[-2:] for s in ks]
        else:
            part['economies']=[s.split('.')[-1] for s in ks]
        parts.append(part)
    return {'parts':parts}

def finish(group,c,menu):
    k=c['id']
    quality=c['quality']
    # The selected-data scope is distinct from the original provider's coverage.
    meta=dict(id=k,title=menu['title'],group=group,period=c['period'],unit=c['unit'],
              quality=quality['code'],check=quality['label'],source=c['sources'][0],
              csv=c['csv'],values=SITE+'digest/'+k+'.html' if c['csv'] else None,
              settings=SITE+'shelf/item/'+k+'.json',guide=HOW,chart=menu['chart'],limit=menu['limit'])
    if not menu['routes']:meta['guide']='未登錄本站圖址。'
    if 'county_links' in c:meta['county_links']=c['county_links']
    if group=='annual':
        migration=[s for s in c['sources'] if s.endswith('/77144')]
        vital=[s for s in c['sources'] if s not in migration]
        assert migration and vital
        months=registration_months(k[-4:])
        assert set(months)==set(vital)
        meta['birth_death_months']=months
        meta['source_by_slot']={s:(migration if s in ('move_in','move_out','net_moves') else vital) for s in menu['routes']}
        meta['guide']+=' 依 source_by_slot 選來源，單一縣市請另開 county_links。'
    if k=='G-WB5104':meta['related_menu']=ROOT+'draw/WB-AG.LND.PRCP.MM.json'
    if c['ready']:meta['ready']=c['ready']
    if c['settings']['maps'] and quality['code'] not in ('D','E'):
        meta['overlays']='本站選項見 settings.maps。'
    if group=='world':
        # Year-only legacy menus originally supplied an empty labels object.
        if not menu['labels']:menu['labels']={s:s+' 年' for s in menu['routes']}
        meta['unit']='依指標名稱及原表定義'
    # World menus can be rebuilt independently. Never retain stale derived evidence.
    for field in ('facts','principles','restrictions'):
        menu.pop(field,None)
    meta.update(facts=facts(group,c,menu['kind']),restrictions=c['limit'],
                principles=ROOT+'principles.txt')
    for field in ('gallery','lite'):menu.pop(field,None)
    if c.get('gallery'):meta['gallery']=c['gallery']
    lite_cards.publish({**meta,**chunk(menu),**menu},c)

def publish(group,c,registry):
    k=c['id']
    settings=c['settings']
    if group=='world':
        finish(group,c,load(OUT/(k+'.json')))
        return
    grade=c['quality']['code']
    routes,labels,types={},{},{}
    if grade=='D':
        kind,chart='source','僅提供來源'
        note='無本站統計值，請向原站查證後再決定製圖方式。'
        if k=='G-WB5104':note='原卡僅來源。另有長期平均降水資料，不能回答單一年份實測降水。'
    elif grade=='E':
        kind,chart='live','須連線查原表'
        note='完整資料須即時查詢，現成圖僅列巴西人口前五州，不可代替全表。'
    elif group=='cases':
        kind,chart='table','資料表'
        note=CASES[k]+' 未登錄直接製圖。'
    else:
        assert c['csv'] and c['rows'] and grade in ('A','B','C')
        for slot,url in settings['plots'].items():
            routes[slot]=url
            labels[slot]=plot_label(group,slot)
            types[slot]=family(group,slot)
        for item in settings['charts']:
            url=item['url']
            params=registry[url]
            assert params['id']==k
            slot='v'+str(len(routes)+1)
            routes[slot]=url
            labels[slot]=item['title']
            t=params.get('method') or params['chart']
            types[slot]='proportional' if t=='symbol' else t
        assert routes and len(set(routes.values()))==len(routes)
        distinct=list(dict.fromkeys(types.values()))
        kind=distinct[0] if len(distinct)==1 else 'choose'
        chart='、'.join(dict.fromkeys(TYPES[t][0] for t in distinct))
        note=TYPES[kind][1] if kind!='choose' else '依指標、地區及目的選圖。多個選項時請勿直接取第一筆。'
    if group in ('weather','weatherplus'):
        note='比較平均日高低溫與降水量，或另看每月雨日。缺少月均溫。'
    default=next(iter(routes)) if len(routes)==1 else None
    entry=dict(kind=kind,chart=chart,limit=note,default_url=routes.get(default),
               menu=ROOT+'draw/'+k+'.json',count=len(routes))
    c['browser']=entry
    if not routes or group in ('weather','weatherplus'):
        c['recommend']['method']=note
    menu=dict(id=k,title=c['title'],source=c['sources'][0],csv=c['csv'],**entry,
              restrictions=c['limit'],sources=c['sources'],proof=c['quality']['proof'],
              default=default,methods={t:dict(chart=TYPES[t][0],why=TYPES[t][1]) for t in dict.fromkeys(types.values())},
              types=types,labels=labels,routes=routes)
    finish(group,c,menu)

def start():
    groups=load('quick/catalog.json')['groups']
    first=[
        'GeoTeachAI｜先按需求選入口，再讀數值、核對原站、單位、期間及地區。原表未讀須明說。',
        '依問題按主題找卡，先選 mini 精簡清單，讀 menu 的 labels 與同鍵 routes，只給符合地區、期間及指標的完整網址。站內不足外查原表。若截斷，改用 parts 的 index。',
        '總量看符號，比例用分層設色，趨勢看折線。能執行 Python 就用原值與相符界線，否則給本站網址。D 僅來源，E 須連線。',
        '先選主題 '+ROOT+'catalog.html','分層 JSON '+ROOT+'catalog.json',
        '臺灣鄉鎮人口、年齡、出生死亡、遷移，先選年再選縣市 '+SITE+'shelf/find.html',
        '縣市分年 '+ROOT+'local.txt',
        '分析通則與選用建議 '+ROOT+'principles.txt',
        '現成圖與課綱 '+SITE+'gallery/start.txt',
        '氣候、洋流、地形、板塊、人口標準圖 '+SITE+'standard/start.txt',
        POLICY,
        '世界各國同年分布 '+ROOT+'world.html','指標中文關鍵字 '+ROOT+'terms.json',
        '臺灣農業縣市與鄉鎮，區分面積及產量 '+ROOT+'farm.html',
        '城市氣溫與降水，區分格點與測站 '+ROOT+'cities.html',
        '臺灣與各國空白底圖 '+SITE+'shelf/blank.html','地形剖面與板塊 '+SITE+'shelf/physical.html',
        '地理圖層與標準座標 '+SITE+'gis/index.html','資料不足或只有來源 '+SITE+'official/start.html',
        '氣象署測站常年值（新竹期間較短） '+SITE+'inquiry/normal.csv',
        '測站來源及站址變動 '+SITE+'investigate/stations.txt',
        '臺灣落花生與芒果種植面積、收量 '+SITE+'inquiry/1.txt',
        '一級行政區圖資與版本 '+SITE+'boundary42/index.html',
        '常用資料卡，請按題意選擇，勿套用示例年份。']
    for key in ['AGE2025','TWA2025','C08','C49','WB-SP.POP.TOTL','WB-SP.DYN.TFRT.IN','WB-AG.LND.FRST.ZS',
                'WB-AG.LND.PRCP.MM','REGJPN','FARMRICET','FARMRICEC','NAT001','EQ01']:
        m=load(OUT/(key+'.json'))
        first.append(m['title']+' '+m['menu'])
    first+=['指定題意的製圖範例。讀選單查資料，題意不符請改選。']
    for k,slot in [('AGE2025','senior_pct'),('TWA2025','births'),('C49','v1'),('WB-SP.POP.TOTL','amount.2024'),('WB-SP.DYN.TFRT.IN','2024')]:
        m=load(OUT/(k+'.json'))
        first.append(m['title']+' · '+m['labels'][slot]+' '+m['routes'][slot])
    first+=['完整分組。依各頁標題選 index，測站按地區分段，世界統計先選 topic。']
    first.extend(g['title']+' '+g['index'] for g in groups.values())
    first.extend([
        '方法由使用者與 AI 自選。menu 的 lite 可分頁讀取，options 附原圖址。csv 是本站整理值，settings 列定義與授權，proof 記錄核對範圍。上游代碼不同不代表來源獨立。',
        '課綱配圖｜直接讀圖與輔助資料 '+SITE+'gallery/lessons.txt',
    ])
    local=['臺灣鄉鎮市區｜按年份點選縣市，內含年底人口與全年登記數。單月及密度另查主題表。']
    for path in sorted(Path('shelf/local').glob('AGE[0-9][0-9][0-9][0-9].txt')):
        year=path.stem[-4:]
        annual=path.with_name('TWA'+year+'.txt')
        assert path.read_text().splitlines()[1:]==annual.read_text().splitlines()[1:]
        local.append(year+' '+SITE+str(path))
    Path('quick/local.txt').write_text('\n'.join(local)+'\n')
    Path('quick/start.txt').write_text('\n'.join(first)+'\n')
