"""Build self-contained, text-first evidence packs from the existing catalogue."""
from source_policy import POLICY, SHORT
import csv
import json
import re
from collections import defaultdict, Counter
from pathlib import Path
from decimal import Decimal

ROOT=Path('investigate')
BASE='https://hch-stack.github.io/GeoTeachAI/'
RULES=('先讀資料種類。只有原站連結時不可報數字。按同地區代碼、期間、定義及單位配對，列出未配對與分母，缺值不補零。'
       '兩個網址或兩個指標不證明來源獨立。區分本站重算、親自查原站及未能查證。差異不取平均，相關不推因果。'
       '用 Python 製圖，沒有實際執行就給相符的完整網址。')
LINK=BASE+'investigate/'

def read(path):
    return json.loads(Path(path).read_bytes())

def save(name,lines):
    body='\n'.join(lines)+'\n'
    if len(body.encode())>32000:
        raise ValueError((name,len(body.encode())))
    (ROOT/name).write_text(body,encoding='utf-8')
    return body

def climate():
    s=read('spatial/stations.json')
    lines=['中央氣象署｜測站常年值 C11，1991–2020，新竹僅 1992–2020。各列先看期間。勿和 NASA 格網或短期自動站拼接。',
           '各站依 1–12 月、年值排列。冬季取 12、1、2 月量合計除以年值，月與年各自四捨五入。海拔差用公尺，兩站溫差÷高度差×100 只描述這對站。',
           '降水量 mm 與年均溫 °C 的官方出處及使用說明',
           *[l for l in Path('inquiry/guide.txt').read_text().splitlines() if 'monthlymean.html' in l or 'MonthlyMean/MOD/Taiwan_' in l or 'cwa.gov.tw/V8/C/information' in l],
           BASE+'spatial/stations.json','雨日為達 0.1 毫米日數，風速為公尺／秒。非逐日預報。']
    normal={}
    with Path('inquiry/normal.csv').open(encoding='utf-8-sig') as f:
        for name,field,period,*values in list(csv.reader(f))[1:]:
            normal[name,field,period]=[float(v) if v else None for v in values]
    for a in s:
        lines.append(f"{a['name']} {a['id']} {a['period']} 經緯度 {a['x']},{a['y']} 站高{a['station_m']}m")
        for field in ('降水量_毫米','氣溫_攝氏','雨日_天','風速_公尺每秒'):
            assert a[field]==normal[a['name'],field,a['period']],(a['name'],field)
            lines.append(field+' '+' '.join('缺' if v is None else str(v) for v in a[field]))
        if a['notes']:lines.append(a['notes'])
    save('stations.txt',lines)
    return s

def carbon():
    d=read('review/independent.json')
    lines=['G-GE5105、G-GE5106｜茂納羅亞 MLO 月均 CO₂，ppm。只比較月濃度，不混用去季節數值。',
           d['independence'],d['verification'],'排除 2022-11 至 2023-07 火山中斷與過渡期，缺值不補。1974 年 5 月前 NOAA 引用 Scripps，非兩套獨立觀測。']
    for k in ('primary','secondary'):
        x=d[k]
        lines.extend([x['name'],x['url'],x['terms'],'對照版本 SHA256 '+x['sha256']])
    lines.extend([BASE+'review/independent.md',BASE+'review/independent.json','月份 NOAA Scripps NOAA減Scripps'])
    seen=set()
    for month,a,b,diff,*_ in d['sample']:
        assert month not in seen and Decimal(str(a))-Decimal(str(b))==Decimal(str(diff))
        seen.add(month)
        lines.append(f'{month} {a:.2f} {b:.2f} {diff:+.2f}')
    assert len(seen)==d['summary']['all_monthly']['n']
    save('co2.txt',lines)
    return d

def crops(packets):
    rows=[]
    for card in sorted(k for k in packets if k.startswith('FARM') and k.endswith('C')):
        town=card[:-1]+'T'
        a,b=packets[card],packets[town]
        assert a['period']==b['period'] and a['fields'][2:]==b['fields'][2:]
        sums=Counter()
        for name,_,_,kg in b['rows']:sums[name[:3]]+=int(kg)
        official={name:(ha,int(kg)) for name,_,ha,kg in a['rows']}
        assert len(official)==len(a['rows'])
        rows.extend([card+' '+town+' '+a['title'],a['credit'],a['terms'],a['limit'],a['source'][0],b['source'][0],
                     '縣市 實際種植或種植面積(公頃) 縣市表公斤 鄉鎮加總公斤 縣減鄉鎮公斤'])
        for name in sorted(set(official)|sums.keys()):
            ha,kg=official.get(name,('缺',None))
            total=sums.get(name)
            rows.append(f"{name} {ha} {kg if kg is not None else '缺'} {total if total is not None else '缺'} {kg-total if None not in (kg,total) else '缺'}")
    save('crops.txt',['2025 農糧署同源核算，縣市列和鄉鎮列不可相加。未列不補零。種植面積不能代替收穫面積算官方單產，稻穀不同於糙米。',*rows])

def front(site,packets):
    ROOT.mkdir(exist_ok=True)
    stations=climate()
    d=carbon()
    crops(packets)
    rows=packets['FARMRICEC']['rows']
    totals=Counter()
    for name,_,_,kg in packets['FARMRICET']['rows']:totals[name[:3]]+=int(kg)
    pairs={r[1]:r for r in packets['C29']['rows']}
    with Path('inquiry/wind.csv').open(encoding='utf-8-sig') as f:
        wind=next(r for r in csv.DictReader(f) if r['站名']=='臺北' and r['1997年UTC月份']=='1')
    rain=next(s for s in Path('inquiry/guide.txt').read_text().splitlines() if s.endswith('/Taiwan_precp.html'))
    rice_map=next(r['url'] for r in packets['FARMRICEC']['routes'] if r['params']['metric']=='稻穀總產量')
    example=' '.join(n[3:]+kg for n,_,_,kg in packets['FARMRICET']['rows'] if n.startswith('花蓮縣'))
    intro=['跨資料查證 v38｜多表比較，先列來源、年份、單位、缺值及共同範圍。網址不同不證明獨立。站內不足外查官方原表，核實後先討論再製圖。',
           '跨主題先讀合併表或點主題再點卡號 '+site+'read.html',
           '全庫組合與核對 '+LINK+'start.txt',
           '中央氣象署 C11 測站 1991–2020｜站名 緯度 海拔m 年均溫°C 12月 1月 2月 年降水mm（常年值，非預報，臺北曾遷站）',
           *[f"{a['name']} {a['y']} {a['station_m']} {a['氣溫_攝氏'][-1]} "+' '.join(str(a['降水量_毫米'][m]) for m in (11,0,1,12)) for a in stations if a['name'] in ('臺北','基隆','高雄','嘉義','阿里山','玉山')],
           '雨量原表 '+rain, '25站 '+LINK+'stations.txt',
           f"臺灣冬季東北季風遇地形抬升，迎風面較易降水，西南部多背風。NOAA 臺北1997年1月 UTC {wind['共同筆數']}筆中東風{wind['東']}、東北風{wind['東北']}，單月單站不能證明兩地長期雨量成因。",site+'inquiry/wind.csv',
           packets['Q04']['credit']+'主流長km/流域km²，未註年，鹽水溪重複已排除。',
           ' '.join('/'.join(r) for r in packets['Q04']['rows'] if r[0] in ('高屏溪','濁水溪','淡水河','曾文溪')),packets['Q04']['routes'][0]['url'],
           'ZE26 北緯23.5°由嘉南平原往東至中央山地，經度°/高程m（NOAA ETOPO1，無田區邊界）',
           ' '.join(r[2]+'/'+r[1] for r in packets['ZE26']['rows'][::5]),packets['ZE26']['routes'][0]['url'],
           '2025 農糧署 FARMRICEC、FARMRICET 同源核算。縣市/實際種植公頃/稻穀公斤/鄉鎮加總公斤。只算一層，未列勿補零，無收穫面積，不算官方單產。',
           *[f'{n}/{ha}/{kg}/{totals.get(n,"缺")}' for n,_,ha,kg in rows],
           '花蓮縣鄉鎮明細示例 kg '+example,
           '未執行 Python 請貼縣市稻穀產量圖 '+rice_map,
           '各作物核對 '+LINK+'crops.txt',
           'C33＋C29 世界銀行 WDI 2024，代碼/65歲以上%/出生時平均餘命（歲）。可能共用聯合國人口估計，不算獨立。',
           ' '.join(f'{code}/{float(v):.5f}/{float(pairs[code][3]):.5f}' for _,code,year,v,_ in packets['C33']['rows'] if pairs[code][2]==year),
           '茂納羅亞 CO₂ 月均 ppm，NOAA GML 與 Scripps（CC BY 4.0）兩套獨立觀測，方法有別。只算同月差，不能判定誰準。',
           '月 NOAA Scripps',*[f'{m} {a} {b}' for m,a,b,*_ in d['sample'] if m.startswith('2021-')],
           '411組及原站 '+LINK+'co2.txt']
    intro.extend([d['primary']['url'],d['secondary']['url'],'只比同站同月，儀器與處理方法不同；資料已配對不等於你已讀原站。',
                  '世界銀行 2022 人口、陸地面積、密度（連線，同源） '+LINK+'density.txt',
                  '資料來源：氣象署 '+read('review/C11.json')['sources'][0],
                  '測站與格網勿拼接。季風解釋另查風向及地形，戶外活動應查即時警報、上游雨量水位與封閉公告。',
                  '稻作、人口、測站等多份資料合併 '+BASE+'handoff.html#multi',
                  '地震、衛星、氣溫與第二來源 '+LINK+'checks.txt',
                  '未說明的缺漏不可推測，原始數字與本站推算分開。'])
    return intro

def compact(lines,site,packets):
    """Keep every existing plot URL and every explicit value row. Move long crop rankings to one download."""
    head=front(site,packets)
    out=[]
    farm=[]
    for line in lines:
        if line.startswith('畫圖 ') and any(h.endswith(' '+line[3:]) for h in head):
            continue
        if line.startswith('完整包 '):line='包 '+line[4:]
        if line.startswith('畫圖 '):line='圖 '+line[3:]
        if line.startswith('FARM'):
            farm.append(line)
            key,title=line.split('｜')[0].split(' ',1)
            p=packets[key]
            out.append(f"{key} {title} {'縣市' if key.endswith('C') else '鄉鎮'}{len(p['rows'])}筆")
        elif line.startswith(('農糧署全年作','種植面積（公頃）前三','收量（公斤）前三')):
            farm.append(line)
            if '前三 ' in line:
                unit='ha' if '種植' in line else 'kg'
                vals=line.split('前三 ')[-1]
                if key not in ('FARM601C','FARM602T','FARMRICEC','FARM601T','FARM602C','FARMRICET'):
                    top=max(Decimal(r[2 if unit=='ha' else 3]) for r in p['rows'])
                    vals='、'.join(v for v in vals.split('、') if Decimal(v.split()[-1])==top)
                out.append(unit+' '+vals)
        elif line.startswith('作物表取'):
            out.append('農糧署全年作，列最高或前三。ha 種植公頃、kg 收量公斤，未列不補零。前三與尾差 '+LINK+'ranking.txt')
        else:
            out.append(line)
    save('ranking.txt',['農業部農糧署｜2025 年全年作，單位同指標，面積含重複期作。稻穀不可當糙米。',site+'api/crop-audit.json',LINK+'crops.txt',*farm])
    out[1:1]=head
    return out

def details(card,info,p):
    r=read(f'review/{card}.json')
    lines=[f"【{card}】{info['title']}",'來源查證 '+r['status']+'｜'+r['next_check']]
    if card=='G-E10':
        lines.append('都市計畫區現況人口未必涵蓋全市。請先查面積單位及設施類別，分開已闢建與計畫值。面積不能當步行可及性。')
    if card in ('C11','C60'):
        lines.append('測站常年值與站址附註 '+LINK+'stations.txt')
    if card.startswith('FARM'):
        lines.append('同源核算 '+LINK+'crops.txt')
    if card in ('G-GE5105','G-GE5106'):
        lines.append('配對月濃度 '+LINK+'co2.txt')
    if r['wdi']:
        lines.append('上游 '+json.dumps(r['wdi'],ensure_ascii=False))
    if r.get('candidate'):
        c=r['candidate']
        lines+=['延伸核對 '+c['provider']+'｜'+r['origin_status'],c['url'],c['scope']]
    elif r.get('leads_not_proof'):
        lines+=['核查線索（未必獨立）',*r['leads_not_proof']]
    if r.get('comparison'):lines.append(r['comparison'])
    if r.get('evidence') and len(json.dumps(r['evidence']))<7500:
        lines.append('既有比對 '+json.dumps(r['evidence'],ensure_ascii=False,separators=(',',':')))
    lines.append(BASE+'review/'+card+'.json')
    if p:
        lines+=['完整固定表 '+str(len(p['rows']))+' 筆' if p['rows'] else '須連線查原值，本站無逐列資料。']
        lines+=list(dict.fromkeys('圖上單位 '+v['params']['chart']+' '+v['units']['display'] for v in p['routes']))
        lines.append(Path('lite',card+'.txt').read_text().rstrip())
    else:
        lines+=['僅列來源，須另取資料並核對授權與觀測範圍。',*info['links']]
    lines.append('【結束 '+card+'】')
    return '\n'.join(lines)

def publish(cards,groups,packets):
    # A single fetch returns complete card sections. Boundaries stay on demand.
    index={}
    start=['GeoTeachAI｜先讀適合問題的合併檔，未涵蓋時再查分類。',RULES,
           '原表缺值時停止，請勿把參考網址當查證結果。測站不等於格網，土地覆蓋不等於作物產量。',
           '臺灣地形、河川、常年氣候、人口、稻作、東亞、CO₂ 及世界樣點 '+BASE+'ready.txt',
           '25 測站氣溫、風速、雨日與雨量、站號站高及遷站註記 '+LINK+'stations.txt',
           '縣市對鄉鎮｜臺灣作物同源差額 '+LINK+'crops.txt',
           '茂納羅亞兩套觀測（同月 ppm） '+LINK+'co2.txt',
           '2022 各國人口、陸地面積及密度連線查詢 '+LINK+'density.txt',
           '氣候、衛星、測站與地震的第二來源與查核限制 '+LINK+'checks.txt',
           '世界樣點跨圖層 '+BASE+'spatial/inquiry36.txt',
           '2020–2024 UTC 全球規模至少6，震央與板塊界線距離 km（USGS 與 PB2002，非災損） '+BASE+'spatial/quakes-distance.csv',
           '按完整年份、同面積範圍、逐事件 id 去重，資料及署名 '+BASE+'spatial/layers.json',
           '無法繼續讀取時，請教師到「合併多份資料」下載單檔 '+BASE+'handoff.html#multi',
           '程式清單 '+LINK+'index.json',
           '主題頁按檔案列卡號與名稱，每份含多張卡。表＝本站有數值，查＝須連線，源＝來源指引。']
    start.insert(1,'可點連結的分層入口 '+BASE+'read.html')
    world=['World Bank WDI｜2022 年，須連原站。依 countryiso3code 和 date 逐筆對齊。核對 indicator.id、lastupdated 及 pages，排除地區合計和空值，分母須正。人口÷陸地面積，再與密度欄相減。三欄不是三個獨立來源。陸地面積不等於國土總面積，年中估計不等於普查常住人口。',
           'SP.POP.TOTL 年中人口（人）','https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2022&format=json&per_page=400',
           'G-G5030 陸地面積（km²）',cards['G-G5030']['links'][1],
           'G-G5029 人口密度（人/km²）',cards['G-G5029']['links'][1],
           '對照日本與韓國的固定資料 C03 '+BASE+'lite/C03.txt','巴西 IBGE 普查 R3901 只作口徑比較 '+BASE+'lite/R3901.txt']
    save('density.txt',world)
    checks=[RULES,'真正不同觀測計畫｜MLO 同月 CO₂ '+LINK+'co2.txt',
            '不同平台或站點不能保證同一指標已被獨立證實。']
    for f in ('paired','sensors','waveforms'):
        checks.append(Path(f'review/{f}.txt').read_text().strip())
    checks+=['NASA POWER 與 ERA5 日均溫，2023 UTC。數據產品不同，可能共用觀測。不得當作地面測站。',
             '卡號 共同日數 平均差（POWER−ERA5，°C） 平均絕對差°C 逐卡來源']
    for k,v in read('review/evidence.json')['temperature'].items():
        checks.append(f"{k} {v['matched']} {v['mean_power_minus_era5_C']} {v['mean_absolute_difference_C']} {BASE}review/{k}.json")
    save('checks.txt',checks)

    for key,label in groups.items():
        listing=[label+'｜每個網址下方是該檔所含資料。表＝數值，查＝連線，源＝來源指引。']
        pages=[]
        sections=[]
        for k,info in cards.items():
            if info['browse']!=key:continue
            if not re.fullmatch('[a-zA-Z0-9_-]+',k):raise ValueError(k)
            section=details(k,info,packets.get(k))
            if sections and len(('\n'.join([RULES,*sections,section])+'\n').encode())>31500:
                pages.append(sections)
                sections=[]
            sections.append(section)
        if sections:pages.append(sections)
        for i,parts in enumerate(pages,1):
            name=f'{key}-{i}.txt'
            save(name,[RULES,*parts])
            listing+=['',LINK+name]
            for part in parts:
                k=part.split('】',1)[0][1:]
                a=cards[k]
                flag={'csv':'表','live':'查','source':'源'}[a['access']]
                listing.append(flag+' '+k+' '+a['title'])
                index[k]=dict(title=a['title'],topic=label,access=a['access'],file=LINK+name,
                              review=read(f'review/{k}.json')['status'])
        save(key+'.txt',listing)
        start.append(label+' '+LINK+key+'.txt')

    if set(index)!=set(cards):raise ValueError('主題目錄與資料庫不一致')
    (ROOT/'index.json').write_text(json.dumps(dict(external_source_policy=POLICY,guide=RULES,start=LINK+'start.txt',cards=index),ensure_ascii=False,separators=(',',':'))+'\n')
    save('start.txt',[start[0],SHORT,*start[1:]])
