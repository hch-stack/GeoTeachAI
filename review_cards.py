"""Build conservative per-card evidence records. Different URLs never prove independence."""
import re,json,csv
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import urlsplit

def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
def write(f,x):Path(f).write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n',encoding='utf8')

def compare(a,b):
    """Compare explicitly reviewed matching keys. No auto-conversion or fuzzy identity."""
    fields=('indicator','definition','unit','period','place','boundary','method')
    missing=[k for k in fields if not str(a.get(k) or '').strip() or not str(b.get(k) or '').strip()]
    if missing:return dict(status='missing_metadata',fields=missing)
    mismatch=[k for k in fields if a[k]!=b[k]]
    if mismatch:return dict(status='different_scope',fields=mismatch)
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (a.get('value'),b.get('value'))):
        return dict(status='missing_value')
    diff=b['value']-a['value']
    family=lambda v:str(v.get('origin') or '').strip().casefold()
    if not family(a) or not family(b):relation='unknown'
    elif family(a)==family(b) or (a.get('url') and a['url']==b.get('url')):relation='shared_origin'
    else:relation='independence_unconfirmed'
    return dict(status='difference_review' if diff else 'same_value',difference=diff,relation=relation)

def checks():
    result={}
    for path in sorted(Path('api').glob('FARM*C.json')):
        key=path.stem
        other=key[:-1]+'T'
        sums=Counter()
        for name,_,_,kg in read('api/'+other+'.json'):sums[name[:3]]+=int(kg)
        reported={r[0]:int(r[3]) for r in read(path)}
        delta={n:reported[n]-sums[n] for n in sorted(reported.keys()&sums.keys()) if reported[n]!=sums[n]}
        result[key]=result[other]=dict(cards=[key,other],matched=len(reported.keys()&sums.keys()),unmatched=sorted(reported.keys()^sums.keys()),county_minus_towns_kg=delta)
    pop={r[0]:int(r[2]) for r in read('api/C08.json')}
    alt={r[0]:int(r[1]) for r in read('api/T36114.json')}
    for k in ['C08','T36114','C49']:
        x=pop if k!='C49' else {r[0]:int(r[2]) for r in read('api/C49.json')}
        result[k]=dict(cards=[k,'C08' if k=='T36114' else 'T36114'],matched=len(x.keys()&alt.keys()),unmatched=sorted(x.keys()-alt.keys()),population_discrepancy=[n for n in x if n in alt and x[n]!=alt[n]])
    return result

def publish(cards,site):
    path=Path('review')
    lineage=read(path/'lineage.json')
    audit=read(path/'evidence.json')
    internal=checks()
    second=read(path/'second.json')
    peaks=read(path/'peaks.json')
    if not second.keys()<=cards.keys():raise ValueError('候選卡號不存在')
    statuses=Counter()
    lookup={}
    rules={
    'people':'另找人口普查或戶籍主管機關。區分常住、戶籍、估計及統計時點。',
    'economy':'另找統計局或央行。確認幣別、當年價、基期、實質或名目。',
    'land':'另查地調機構或不同地形產品。核對垂直基準、觀測日期及解析度。',
    'water':'另找水文站或海洋觀測。核對深度、流向、集水區及水文年。',
    'climate':'另查氣象站或不同再分析產品。核對時區、海拔及累計方式。',
    'ecology':'另查野外調查或不同遙測產品。記錄數不能代替族群數。',
    'culture':'另查原始史料或普查問卷。保留自我認同、調查語言及年代。',
    'maps':'另找有測繪年代的原圖。核對座標、比例尺、界線版本和授權。',
    'livelihood':'另查產業主管機關年報，分清產量、面積、金額與期別。',
    'taiwan':'另查地方政府原表。確認行政區代碼、民國年及統計基準日。',
    'other':'另尋原始發布機關或獨立研究。核對指標定義、版本、地區、單位與時間。'}
    for k,d in cards.items():
        links=d['links']
        hosts=sorted({urlsplit(u).hostname for u in links})
        status='待找第二來源' if len(hosts)==1 else '多站待判定'
        hint=rules[d['topic']]
        code=[];agencies={};leads=[];proof=None;layers=[]
        for url in links:
            m=re.search(r'data\.gov\.tw/(?:api/v2/rest/)?dataset/(\d+)',url)
            if m and m[1] in lineage['TW']:agencies[m[1]]=lineage['TW'][m[1]]
            m=re.search(r'worldbank\.org/.*?indicator/([A-Z0-9_.]+)',url)
            if m and m[1] in lineage['WDI'] and m[1] not in code:code.append(m[1])
        if code:
            status='已追溯指標上游'
            leads=['https://api.worldbank.org/v2/indicator/'+c+'?format=json' for c in code]
            hint+=' 查 sourceOrganization，同一機構供給 WDI 的原表不能充當獨立證據。'
        if agencies:
            status='已辨認提供機關'
            leads+=['https://data.gov.tw/api/v2/rest/dataset/'+i for i in agencies]
            hint+=' 資料平台、原表和同機關轉載仍可能同源。'
        if k in internal:
            proof=internal[k]
            leads=[site+'api/'+i+'.json' for i in proof['cards']]
            status='同源核算'
            hint='農糧署全年作縣市減鄉鎮合計，保留收量公斤差額。' if k.startswith('FARM') else '同為戶政司，僅比 2025 年底總人口，未驗證高齡人數。'
        elif k in audit['temperature']:
            proof=audit['temperature'][k]
            status='雙產品已比對'
            hint=f"NASA POWER 與 ERA5 經 Open-Meteo，2023 UTC 共同 {proof['matched']} 日，日均溫平均絕對差 {proof['mean_absolute_difference_C']} °C。格點與海拔可能不同，可能共用觀測。"
            leads=links[1:]
        elif k.startswith('ZQ') or k=='G-PL48':
            status='地震目錄部分配對'
            proof=dict(url=site+'review/evidence.json',scope='2020–2024 全球樣本，按事件碼再篩選卡片範圍。僅地震，非火山。')
            leads=audit['quakes']['links'];layers=['quakes','plates']
            hint='以事件碼核對 USGS 與 GFZ 配對，按題目篩選地區和日期。未配對或一對多須人工查證。'
        elif k=='R3901':
            status='口徑不同'
            proof=read('api/comparison.json')
            leads=proof['links'][1:]
            hint=proof['note']
        elif k=='P3901':hint='兩機構窗口取用不完整，不列為已查證。'
        elif k=='P3902':hint='聯準會連線受阻。只有歐洲央行資料，無法完成每日匯率比對。'
        elif k.startswith('CL') and k[2:].isdigit():
            layers=['climate']
            hint='用相同期間及經緯度另取當地站或 ERA5。NASA 同一產品的兩個地點不構成第二來源。'
            leads=['https://open-meteo.com/en/docs/historical-weather-api']
        elif k.startswith('ZE'):
            layers=['profiles']
            leads=['https://www.ncei.noaa.gov/products/etopo-global-relief-model']
            hint='ETOPO1 可與 ETOPO 2022 同點對照，兩者不是獨立觀測。'
        elif k.startswith('ZO'):
            layers=['ocean']
            leads=['https://marine.copernicus.eu/']
            hint='另查相同海域的表層流速、流向及海溫。先核對深度與統計期，模式值與浮標不同。'
        elif k=='Q01':layers=['basins','tw']
        elif k=='N36C':layers=['plates','quakes']
        elif any('50m_lakes' in l for l in links):layers=['lakes']
        elif any('50m_rivers' in l for l in links):layers=['rivers']
        elif 'api.gbif.org' in hosts:
            hint='追溯 GBIF datasetKey 與採集機構，依紀錄識別碼去重。轉載同一筆標本不算獨立觀察。'
        elif 'rest.isric.org' in hosts:
            hint='另查實測土壤剖面，同地點同深度配對。檢查 SoilGrids 倍率及模型誤差。'
            leads=['https://www.isric.org/explore/wosis']
        elif 'bulks-faostat.fao.org' in hosts:
            hint='查國家農業統計。地區、作物、期作、要素碼、單位與估算旗標都須一致。FAO 可能轉載國家原表。'
        if not leads and len(links)>1:leads=links[1:]
        candidate=second.get(k)
        if candidate:
            if candidate['url'] in links or not candidate['url'].startswith('https://'):
                raise ValueError('候選重複或網址格式錯誤 '+k)
            leads=list(dict.fromkeys([candidate['url']]+leads))
            status='候選可讀，仍待比對' if candidate['checked'] else '候選取用待核'
            hint=candidate['provider']+' · '+candidate['origin_status']+'。'+candidate['scope']
            if any(p['card']==k for p in peaks):
                proof=[p for p in peaks if p['card']==k]
        if k.startswith('ZS'):layers=['soil','cover']
        if k in ('N36A','N36B','G-B04'):layers=['geology']
        if k in ('G-PL48','V01','N36D','M-06'):layers=list(dict.fromkeys(layers+['volcano','plates']))
        if k in ('N36E','EXT049','M-20'):layers=['ice']
        if k in ('Q07','M-26') or k.startswith('G-CT52'):layers=['cover']
        data=dict(id=k,title=d['title'],sources=links,hosts=hosts,provider=agencies,wdi={c:lineage['WDI'][c] for c in code},
                  period=d.get('period'),unit=d.get('unit'),status=status,independence='未確認',next_check=hint,
                  leads_not_proof=leads,evidence=proof,layers=layers)
        if candidate:
            data['candidate']=candidate
            data['origin_status']=candidate['origin_status']
        if k in ('G-GE5105','G-GE5106'):
            status='獨立觀測，處理方法有別'
            hint='茂納羅亞 NOAA 與 Scripps，1991–2025 配對 411 個月。1 月去季節值僅 34 組，方法不完全相同。不可合併取平均。'+site+'review/independent.json'
            data.update(status=status,independence='兩套觀測計畫，限已配對時段',origin_status=status,next_check=hint,comparison=site+'review/independent.json')
        write(path/(k+'.json'),data)
        statuses[status]+=1
        lookup[k]=(status,hint,layers)
    write(path/'index.json',dict(total=len(cards),counts=dict(statuses),card_url=site+'review/{id}.json',list=site+'review/catalog.csv',
        origins=site+'review/origins.json',procedure='origin_status 為來源關係，不能據此宣稱數值已獨立驗證。先查來源鏈、定義、單位、時地及界線。無配對保留缺漏。僅在同口徑時列差值，衝突不平均。leads_not_proof 為線索，非獨立性證明。',evidence=site+'review/evidence.json'))
    with (path/'catalog.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['編號','主題','目前證據','查核方式','查證檔'])
        for k,(s,h,l) in lookup.items():w.writerow([k,cards[k]['title'],s,h,k+'.json'])
    return lookup
