"""Repeatable offline audit of the 314 CSV cards not mapped at de97657ec.

This baseline is deliberately independent of the current studio/catalog.json.
Reproduce the original list with [id for id, row in
json.loads(git_show_de97657ec_studio_catalog_json).items() if row['status']=='csv'].
This validates stored rows, metadata and joins, not the current upstream service.
"""
import csv
import hashlib
import json
from math import isfinite
from pathlib import Path

BASELINE = 'de97657ec'
IDS = sorted("""
A3701 C03 C04 C06 C101 C107 C108 C109 C111 C13 C14 C15 C17 C19 C21 C22 C25 C27
C28 C33 C34 C35 C39 C43 C45 C46 C47 C53 C54 C55 C56 C57 C58 C66 C68 C69 C70 C73
C74 C76 C77 C78 C81 C82 C83 C91 C94 C95 C96 C97 C98 D104 D109 D110 D116 D121 D122
EQ01 G-GE5106 G-NT04 N10 Q04 R24A T04 T3802 T3803 T3804 T3903 T3905 V01
""".split() + [f'{p}{n:02}' for p,count in [('RG',105),('ZE',40),('CL',56),('PH',42),('HT',4)]
               for n in range(1,count+1) if p!='PH' or n not in (13,14,15)])
assert len(set(IDS)) == len(IDS) == 314
TAIL = ['資料卡','期間範圍','單位說明','限制說明','原始來源','權利條款','完整署名']
HEAD = ['基準版本','卡號','主題','工坊狀態','實際欄位','筆數','原表期間或版本','實際年次或時序',
        '空間單位','欄位單位','建議方法（非已上線清單）','空間核對與限制','資料原有限制',
        'CSV 逐列引用來源','資料卡','CSV','CSV SHA-256','既有 WDI 檢核版本','既有 WDI 檢核值數','查核範圍']
SITE = 'https://hch-stack.github.io/GeoTeachAI/'
NOTES = {
    'A3701':('單一格點','折線圖','年際比較，格點不代表整個臺北市。'),
    'C06':('觀光據點','折線圖','缺座標，人次按月分列。'),
    'C21':('水庫','百分比堆疊長條圖','分區名稱不代表水庫位置或供水區域。'),
    'C47':('水庫','長條圖','需核對水庫位置，未附座標。'),
    'C55':('市區公車月統計','折線圖','缺路線幾何，不能推定站點分布。'),
    'C56':('商港','長條圖或補港址後用分級符號圖','未附港口座標。'),
    'C57':('商港','長條圖或補港址後用分級符號圖','未附港口座標。'),
    'C58':('國家風景區','長條圖','缺相符的風景區界線。'),
    'G-GE5106':('測站序列','折線圖','一月濃度，非逐年平均。'),
    'G-NT04':('四個採樣點','多系列折線圖','缺座標，僅對照共同採樣日。'),
    'N10':('經緯線','經緯網','角度非點座標，須另訂投影及圖幅。'),
    'Q04':('主流及集水區統計','長條圖或散布圖','無河道線形及流域界線。'),
    'T04':('臺北市','折線圖','單一城市，不含個別工廠位置。'),
    'T3802':('都市計畫及分區','分組長條圖','需對應都市計畫分區圖，不可套用行政界。'),
    'T3803':('臺北市','折線圖','市級時間序列，無工廠座標。')
}
TW = {
    'C22':'生活用水相對指數可做分層設色圖，等權平均為 100。',
    'C43':'按作物分開，以分級符號圖表示面積或產量。單產須另核收穫面積。',
    'C54':'分開戶數和面積，以分級符號圖呈現。',
    'C66':'遷入與遷出人數用分級符號圖。淨遷入另分正負。',
    'C76':'各項家數用分級符號圖，作物可能重複，不得加總。',
    'C77':'家數用分級符號圖。級距家數除以非零稻作家數可另做分層設色圖。',
    'C78':'公頃數用分級符號圖。灌溉面積除以非零可耕作面積可另做分層設色圖。',
    'C111':'面積和糙米產量各用分級符號圖。單產分母須為非零收穫面積。',
    'T3804':'人數分級符號圖，僅六都。',
    'T3905':'出生及死亡人數用分級符號圖，自然增減另分正負。'
}

def read(file):
    return json.loads(Path(file).read_text())

def timeframe(h,rows):
    for field in ('年份','年','年底','年月','月份','月日','月','時間UTC'):
        if field in h:
            labels={r[h.index(field)] for r in rows}
            return field+' '+'、'.join(sorted(labels,key=lambda x:x.zfill(8)))
    return '未另列時序，見期間或版本'

def geography(k,h,rows,world,county,town):
    if h[0] in ('經濟體','地區'):
        keys={(r[1],r[2]) for r in rows}
        codes={r[1] for r in rows}
        years={r[2] for r in rows}
        assert len(keys)==len(rows)==len(codes)*len(years),k
        missing=codes-world
        method=[]
        if k.startswith('RG'):
            for label in h[3:]:
                how='分層設色圖'
                if label.startswith(('航空客運量','貨櫃港口運量','鐵路貨運周轉量')):
                    how='分級符號圖'
                if label.startswith('淨移民人數'):
                    how='正負分開的分級符號圖'
                method.append(label+'用'+how)
        elif k=='C98':
            method.append('淨移民人數須分正負的分級符號圖')
        elif h[0]=='經濟體' or k in ('C03','C34','C95'):
            method.append('總量用分級符號圖')
        else:
            method.append('分層設色圖')
        assert all(isfinite(float(r[i])) for r in rows for i in ([3,4] if k.startswith('RG') else [3])),k
        coverage=f'底圖代碼匹配 {len(codes-missing)}/{len(codes)}。'
        if missing:
            coverage+='缺 '+ '、'.join(sorted(missing))+'，不得補零。'
        if len(codes)<=3:
            coverage+='僅選定經濟體，宜並列原值或長條圖。'
        return str(len(codes))+' 個經濟體','。'.join(method),coverage+'不同年或不同欄位分圖。'
    if k in TW or k in ('C45','C46'):
        i=1 if k in ('C43','C45','C46','C78') else 0
        local=k in ('C111','C43','C54')
        units={r[i] for r in rows}
        geo=town if local else county
        missing=units-geo
        assert missing==({'其他'} if k in ('C45','C46') else set()),k
        method=TW.get(k,'宜用長條圖，已配對的交易來源地可另用分級符號圖。')
        note=f'底圖名稱匹配 {len(units-missing)}/{len(units)}。'
        if missing:note+='其他為彙整項，不可落圖或重算占比。'
        return '臺中市各區' if local else '縣市',method,note+'跨年須核界線版本。'
    if '最西經度' in h:
        for r in rows:
            west,east,south,north=map(float,r[3:7])
            assert -180<=west<=east<=180 and -90<=south<=north<=90,k
        return '地物外接框','範圍示意圖','只有經緯極值，缺實際線面幾何，不可當作地物界線。'
    if any(c.endswith('經度') for c in h):
        ix=next(i for i,c in enumerate(h) if c.endswith('經度'))
        iy=next(i for i,c in enumerate(h) if c.endswith('緯度'))
        points={(float(r[ix]),float(r[iy])) for r in rows}
        assert all(-180<=x<=180 and -90<=y<=90 for x,y in points),k
        note=f'{len(points)} 組不同位置通過經緯範圍檢查。'
        if k.startswith('CL'):
            assert all({int(r[3]) for r in rows if r[0]==name}==set(range(1,13)) for name in {r[0] for r in rows}),k
            return '格網查詢樣點','點位圖與氣候圖',note+'查詢點非測站，月平均每日雨量不可直接相加。'
        if k.startswith('ZE'):
            assert all(float(a[0])<float(b[0]) for a,b in zip(rows,rows[1:])),k
            return '沿線高程樣點','取樣路徑及剖面圖',note+'單線不可推估全區等高線。'
        if k=='EQ01':return '震央','事件點位圖',note+'不可推論發震斷層或災損。'
        if k=='T3903':return '車站','位置圖',note+'不可依列序連成軌道。'
        return '圖載地物點','位置圖',note+'地名位置及圖載資料不可取代實測。'
    return NOTES[k]

def publish():
    cards=read('api/cards.json')
    verified=read('api/verified.json')
    extra=read('studio/extra.json') if Path('studio/extra.json').exists() else {}
    world={g[0] for g in read('geo/world.json')}
    county={g[1] for g in read('geo/county.json')}
    town={g[1] for g in read('geo/town.json')}
    matrix=[]
    for k in IDS:
        c=cards[k]
        path=Path('samples')/(k+'.csv')
        with path.open(encoding='utf-8-sig',newline='') as f:
            header,*data=csv.reader(f)
        h=header[:-7]
        assert data and header[-7:]==TAIL and c['fields']==h and len(data)==c['count'],k
        assert all(len(row)==len(header) and all(field.strip() for field in row) for row in data),k
        assert all(row[-7:-3]==[k,c['period'],c['unit'],c['limit']] for row in data),k
        sources=sorted({source for r in data for source in r[-3].split()})
        assert sources and set(sources)<=set(c['links']),k
        rows=[r[:-7] for r in data]
        assert rows==read('api/'+k+'.json'),k
        previous=verified.get(k,{})
        if previous:
            assert previous['checks']==len(rows)*len(previous['codes']),k
            assert all(any(code in url for url in sources) for code in previous['codes']),k
        if h[-1]=='單位':
            assert all(r[-1]==c['unit'] for r in rows),k
        space,method,note=geography(k,h,rows,world,county,town)
        matrix.append([BASELINE,k,c['title'],'新增製圖，限已列設定' if k in extra else '尚未配對',
            '｜'.join(h),len(rows),c['period'],timeframe(h,rows),space,c['unit'],method,note,
            c['limit'],' '.join(sources),c['url'],SITE+str(path),
            hashlib.sha256(path.read_bytes()).hexdigest(),previous.get('version','未列'),previous.get('checks','未列'),
            '本庫 CSV 與 JSON 逐列核對，檢查單位、時空欄位及底圖相容性，未重查上游即時值'])
    with Path('studio/audit.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(HEAD)
        w.writerows(matrix)

if __name__=='__main__':
    publish()
