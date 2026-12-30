"""Small, independently readable views of the validated chart inputs."""
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from html import escape
from pathlib import Path
import json

CAUTION = {
    'bar':'先比較同年同單位，勿把選列項目合計當全體。',
    'line':'確認時間或距離間隔，不跨缺年推算趨勢。',
    'scatter':'核對同一觀測單位，不用相關性證明原因。',
    'map':'比率須核對分母，分位數同色不保證跨圖數值相同。',
    'symbol':'比較圓面積，不比較半徑或行政區面積。未列不補零。',
    'points':'事件樣本不能當完整災害清單。',
    'coordinates':'樣點不等於全區，先核對經緯度順序。',
    'radius':'直線距離不是道路距離，範圍內事件數不是風險。',
    'climate':'格網日平均降水量須換算才是估計月量。',
    'pyramid':'確認年齡分組、兩軸和單位一致。'
}


def write(path,lines):
    text='\n'.join(line.rstrip() for line in lines)+'\n'
    assert len(text.encode())<=32000,(path,len(text.encode()))
    Path(path).write_text(text)


def first_page(site,packets,groups):
    path=Path('ready.txt')
    text=path.read_text().splitlines()
    lines=['','依主題找資料（可直接貼主題網址）。若無法讀下一頁，請老師複製單卡文字。']
    lines.extend(label+' '+site+'lite/'+key+'.txt' for key,label in groups.items())
    lines+=['可執行 Python 時先審閱 '+site+'draw.py 和 '+site+'chart.py ，兩檔放同一目錄，執行 python draw.py C49 1。無法出圖時回傳相符的畫圖網址。']
    lines.append('世界銀行八項跨年資料，需連線 '+site+'lite/world-series.txt')
    lines[1:1]=[
        '補充 20 個探究主題，先讀 '+site+'inquiry/guide.txt',
        '先查相同年份、地區、定義與單位。轉載同一份調查不算獨立來源，數值有衝突並列來源，不得平均或猜測。',
        '農糧署 2025 全年作落花生收量 雲林 35007453、彰化 7423920 公斤。臺南本地種與改良種芒果合計 2021–2025 依序 82761171、45544906、87926997、61914224、43981459 公斤。'+site+'inquiry/1.txt',
        '氣象署 1991–2020 冬季 12、1、2 月平均雨日（≥0.1 mm）相加，基隆 57.0、高雄 9.2 天。非預報。'+site+'inquiry/3.txt',
        'NOAA ISD 1997 年澎湖與臺北站同時刻 2707 筆平均風速，依序 4.046、2.621 公尺／秒。最多來向東北、東。'+site+'inquiry/4.txt',
        '水利署重要河川圖 https://www.wra.gov.tw/cp.aspx?n=3257&dn=3258 濁水溪從合歡山主峰與東峰間流至彰化大城與雲林麥寮之間入海。https://www.wra.gov.tw/cp.aspx?n=3281&dn=3282',
        '畜牧普查只有全國值。查縣市豬與乳牛須另取 '+site+'inquiry/2.txt',
        '地形、季風、首都高程、地震距離、跨年農業能源水資源 '+site+'inquiry/index.json']
    lines[1:1]=['全球土壤、岩性、年代、土地覆蓋、地震疊圖與量距 '+site+'spatial/README.txt','逐卡查證 '+site+'review/{id}.json 以卡號取代 {id}。第二網址不等於獨立證據。']
    lines.insert(1,'推薦方法與限制，可自訂。'+site+'spatial/methods.json')
    a=json.loads(Path('spatial/results.json').read_text())['summary'][1]
    assert (a['topic'],a['year'],a['km'])==('quakes','all',100)
    lines[0:0]=[f"本站預先統計，USGS 全球 2020–2024 UTC 規模≥6，震央距 PB2002 邊界≤100公里 {a['near']}/{a['total']} 起（{a['percent']}%）。不能預測災害。請附製圖連結 "+site+'spatial/lab.html?topic=quakes&year=all&km=100',
        '地震與火山逐年或全期條件見 '+site+'spatial/summary.txt','NOAA 與 Scripps 獨立觀測 '+site+'review/independent.json']
    lines[0:0]=['全球自選範圍 '+site+'spatial/explore.txt','潮位與太陽 '+site+'review/paired.txt','全部資料短目錄 '+site+'guide/start.txt','地形、河川、氣候、土壤與土地覆蓋 '+site+'spatial/nature.txt','花蓮地震四測網 '+site+'review/waveforms.txt','衛星同日觀測 '+site+'review/sensors.txt']
    write(Path('lite/extras32.txt'),lines)
    lines=[l for l in lines if any(x in l for x in ['427/651','/inquiry/guide.txt','guide/start.txt','spatial/explore.txt'])]+[label+' '+site+'lite/'+key+'.txt' for key,label in groups.items()]
    lines[:0]=['跨區比較與全球查點 '+site+'spatial/compare.txt','分區界線與完整表 '+site+'direct/start.txt','更多統計與查證 '+site+'lite/extras32.txt']
    middle=packets['C49']['boundaries']['districts']['shapes']['臺中市中區']
    lines[:0]=['C49 臺中市中區完整 SVG 路徑，圖面座標非經緯度，內政部村里界合併簡化。其他區見 '+site+'direct/districts.txt',middle[0],
        'R3901 完整 27 筆直讀 '+packets['R3901']['source'][1]+' 首列是欄名。D1C 代碼，D1N 名稱，V 人口。排名排除 53，總計保留。']
    text[1:1]=['依問題選圖層、行政區土地覆蓋與五圖層分析 '+site+'spatial/guide35.txt','20 個高程、坡度、距河、土壤、土地覆蓋實算樣點 '+site+'spatial/points35.txt','逐列資料、WGS84 經緯度與巴西明細下載 '+site+'direct/access.txt']
    text[6:6]=lines
    # Keep local aggregates separate from the original town rows.
    p=packets['C08']
    totals=defaultdict(lambda:[0,0])
    for name,year,n,a in p['rows']:
        assert year=='2025'
        totals[name[:3]][0]+=int(n)
        totals[name[:3]][1]+=int(a)
    assert len(totals)==22 and sum(v[0] for v in totals.values())==23299132
    areas=defaultdict(Decimal)
    population={r[0]:r[2] for r in p['rows']}
    land=packets['T36114']
    assert set(population)=={r[0] for r in land['rows']} and len(land['rows'])==368
    for name,n,area,_ in land['rows']:
        assert n==population[name] and Decimal(area)>0
        areas[name[:3]]+=Decimal(area)
    text+=['','C08、T36114 2025 年底，依 368 個鄉鎮市區加總，與臺中各區重疊。戶籍人口除以所列面積得每平方公里人數，不代表實住密度。不含東沙與南沙無人口值列。','來源 '+' '.join(land['source']),
           '縣市 | 戶籍人口 | 65歲以上（人） | 面積平方公里 | 人／平方公里']
    text.extend(f'{n} | {v[0]} | {v[1]} | {areas[n]} | {Decimal(v[0])/areas[n]:.2f}' for n,v in totals.items())
    import inquiry36
    extra=[]
    for key in ['CL36','C56','C66']:
        p=packets[key]
        extra.extend(['',key+' '+p['title']+' '+p['period']+' '+p['unit'],p['limit'],' | '.join(p['fields'])])
        extra.extend(' | '.join(r) for r in p['rows'])
        extra.extend('畫圖 '+v['title']+' '+v['url'] for v in p['routes'])
        extra.append('來源 '+' '.join(p['source']))
    write('lite/extra36.txt',[inquiry36.CLIMATE]+extra)
    text.append('基隆恆春氣候 CL36、商港 C56、遷移 C66 '+site+'lite/extra36.txt')
    text[1:1]=inquiry36.handout(site)
    # Deduplicate repeated identical agricultural citations without losing the mapping.
    out=[]
    sources={}
    for line in text:
        if line.startswith('來源 https://agr.afa.gov.tw/'):
            if line in sources:
                line='來源同 '+sources[line]
            else:
                sources[line]=card
        if line.startswith('FARM'):
            card=line.split()[0]
        if line.startswith('CL01 ') or ('CL01&' in line and '新潟' in line):
            out.append('CL01 網站成圖圖例固定為左軸「平均氣溫 °C」、右軸「估計月雨量 mm」。mm/day 僅用於原表，不能寫進圖例。請印出完整製圖網址。')
        out.append(line)
    import inquiry37
    text=inquiry37.compact(out,site,packets)
    text.insert(1,"空白地圖與甲乙卷 "+site+"workshop/guide.txt")
    write(path,text)


def publish(cards,groups,site,dump):
    root=Path('lite')
    root.mkdir(exist_ok=True)
    series(root)
    files={}
    packets={}
    index=[]
    def asset(path):
        files[path]=sha256(Path(path).read_bytes()).hexdigest()
    asset('chart.py')
    for geo in ['geo/world.json','geo/county.json','geo/town.json','districts.json']:
        asset(geo)
    verified=json.loads(Path('api/verified.json').read_text())
    for topic,label in groups.items():
        lines=[label+'｜先核對主題、地名與年期。開啟每張卡的文字檔，可讀統計、限制與製圖網址。']
        sources=[label+'｜只列來源線索。需另向原站核對年份、授權與數值，不可當作已讀取。']
        count=0
        for k,d in cards.items():
            if d['browse']!=topic:continue
            if 'ready' not in d:
                sources.append(k+' '+d['title']+' '+site+'cards/'+k+'.txt')
                continue
            p=json.loads(Path('api/ready/'+k+'.json').read_text())
            packets[k]=p
            count+=1
            keyfile=root/(k+'.txt')
            rows=p['rows']
            views=p['routes']
            places=list(dict.fromkeys(v['params'].get('place','') for v in views))
            places='、'.join(x for x in places if x)
            lines.append(k+' '+p['title']+' '+p['period']+' '+places+' '+site+str(keyfile))
            if rows:asset('api/'+k+'.json')
            else:asset('api/ready/'+k+'.json')
            asset('api/'+k+'-links.json')
            body=[k+' '+p['title'],p['period']+'｜'+p['unit'],p['limit'],p['credit'],p['terms']]
            body+=['來源 '+url for url in p['source']]
            if k in verified:
                body+=['世界銀行延伸查詢，按經濟體代碼與年份配對。排除區域合計，核對分頁、指標與版本，缺年不能外推。外部更新值須重新核對。']
                body+=['原始查詢 '+url for url in verified[k]['original']]
            if k.startswith('CL') and '月' in p['fields']:
                body.append('估計月降水量用毫米／日乘當月天數，2001–2025 年二月平均 28.24 日。日平均量不能推算雨日機率。')
            if 'audit' in p:body+=['查核 '+p['audit'],'計算官方單產前需查收穫或結實面積，不可直接採用種植面積。']
            for typ in dict.fromkeys(v['params']['chart'] for v in views):
                v=next(r for r in views if r['params']['chart']==typ)
                body.append('建議 '+v['analysis']+' 留意 '+CAUTION[typ])
            body+=['完整包 '+p['packet']]
            body+=['Python '+site+'draw.py 搭配 '+site+'chart.py 。執行 python draw.py '+k+' 圖號。無法執行時只給相符的畫圖網址。']
            for geo,b in p['boundaries'].items():
                url=site+('districts.json' if geo=='districts' else 'geo/'+geo+'.json')
                body+=['單區小檔索引 '+site+'direct/'+geo+'.txt','另取界線 '+geo+' '+url,b['credit']+' '+b['terms'],b['format']]
            if rows:
                body.extend(['每頁最多 40 筆，依 next 讀至末頁 '+site+'direct/rows/'+k+'-1.json','僅數值 '+site+'api/'+k+'.json','統計表 '+p['csv'],f'共 {len(rows)} 筆。第一列核對 '+' | '.join(rows[0])])
            else:
                body.append('需連線查詢，預期 27 個單位，未取值不得排名。使用 python draw.py R3901 1 或畫圖網址。')
            body.append('第二來源查證 '+site+'review/'+k+'.json')
            plots=[]
            for v in views:
                plots.append('畫圖 '+str(v['number'])+' '+v['title']+' '+v['params']['chart']+' '+v['geo']+' '+v['url'])
            for rule in dict.fromkeys(v['rule'] for v in views if 'rule' in v):body.append('配對 '+rule)
            if any(v.get('unmatched') for v in views):body.append('未配對 '+'、'.join(sorted({c for v in views for c in v.get('unmatched',[])})))
            values=[' | '.join(p['fields'])]+[' | '.join(row) for row in rows] if rows else []
            if len('\n'.join(body+plots+values).encode())>31000:
                write(root/(k+'-plots.txt'),plots)
                plots=['全部畫圖網址 '+site+'lite/'+k+'-plots.txt',plots[0]]
            write(keyfile,body+plots+values)
        if len(sources)>1:
            for start in range(1,len(sources),100):
                part=root/(topic+'-sources-'+str(start//100+1)+'.txt')
                write(part,[sources[0]]+sources[start:start+100])
                lines.append('另查來源，沒有本站數值 '+site+str(part))
        write(root/(topic+'.txt'),lines)
        index.append(dict(topic=label,count=count,url=site+'lite/'+topic+'.txt'))
    import direct32
    direct32.build(site,packets)
    import access34
    access34.publish(site,packets)
    first_page(site,packets,groups)
    import inquiry37
    inquiry37.publish(cards,groups,packets)
    dump(root/'index.json',index)
    # Split file checks so a single request doesn't need every card's digests.
    buckets=[{k:v for k,v in files.items() if not k.startswith('api/')} for _ in range(16)]
    for key in packets:
        bucket=buckets[sha256(key.encode()).digest()[0]%16]
        for path in ('api/'+key+'-links.json',('api/ready/' if key=='R3901' else 'api/')+key+'.json'):
            bucket[path]=files[path]
    hashes=[]
    for n,bucket in enumerate(buckets):
        path=root/f'files-{n}.json'
        dump(path,bucket)
        hashes.append(sha256(path.read_bytes()).hexdigest())
    Path('draw.py').write_text(Path('draw.part').read_text().replace('@@HASH@@',repr(hashes)).replace('def verify(',Path('print_svg.py').read_text()+'\ndef verify('))
    return ''.join(f'<p><button type="button" data-copy="topic{i}">複製</button>　<a href="{item["url"]}">{escape(item["topic"])}（{item["count"]} 份）</a><span hidden id="topic{i}">{item["url"]}</span></p>' for i,item in enumerate(index))


def series(root):
    indicators={
        'SP.POP.TOTL':'總人口（人）',
        'SP.URB.TOTL.IN.ZS':'都市人口占比（%），各地都市定義可能不同',
        'EN.POP.DNST':'人口密度（人／平方公里陸地）',
        'AG.LND.FRST.ZS':'森林占陸地面積（%），兩年相減用百分點',
        'NY.GDP.PCAP.CD':'人均 GDP（當年美元），未調整物價',
        'EN.GHG.CO2.MT.CE.AR5':'二氧化碳排放，不含土地利用變化及林業（百萬公噸 CO₂ 當量）。換算每人公噸先乘一百萬，再除同年同地人口',
        'SL.UEM.TOTL.ZS':'失業率（占勞動力 %，ILO 模型估計）',
        'FP.CPI.TOTL.ZG':'消費者物價通膨率（年增 %）'}
    lines=['世界銀行 WDI｜2010–2024 多年查詢，需連線。非固定數值，先核對各指標來源、版本、授權及回應頁數。',
           '先取經濟體名錄 https://api.worldbank.org/v2/country?format=json&per_page=400',
           '用名錄 id 對應 countryiso3code，去除 region.value 為 Aggregates 的彙總列。經濟體不等於主權國家。',
           '按代碼及年份配對，每地每年一列。列出未配對項，缺值不得補零。跨年比較使用共同有值樣本。相關不等於因果。',
           '時間序列可畫折線，成對指標用散布圖。自行用 Python 製圖時附來源、年份與限制。不可套用其他年份的網站畫圖連結。']
    for code,label in indicators.items():
        lines.append(label+' https://api.worldbank.org/v2/country/all/indicator/'+code+'?format=json&per_page=20000&date=2010:2024')
    write(root/'world-series.txt',lines)
