"""Build one multi-indicator teaching profile per verified WDI economy.

Run from any directory using Python 3.10+. Data can be cached outside this repo via
--cache /some/path; omit for a fresh release. Use --check to audit a local build.
"""
import argparse, csv, hashlib, json, math, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = 'https://api.worldbank.org/v2/'
IDS = {
'SP.POP.TOTL': '年中人口（人）',
'EN.POP.DNST': '人口密度（人／平方公里陸地）',
'SP.POP.0014.TO.ZS': '0–14 歲占比（%）',
'SP.POP.65UP.TO.ZS': '65 歲以上占比（%）',
'SP.DYN.TFRT.IN': '總生育率（每名女性生育數）',
'SP.URB.TOTL.IN.ZS': '都市人口占比（%）',
'AG.LND.FRST.ZS': '森林占陸地面積（%）',
'AG.LND.AGRI.ZS': '農地占陸地面積（%）',
'EG.ELC.ACCS.ZS': '有電可用人口占比（%）',
'NY.GDP.PCAP.CD': '人均 GDP（當年美元）',
}
YEARS = range(2010,2025)
def url(code):
    return BASE+'country/all/indicator/'+code+'?format=json&per_page=20000&date=2010:2024'
def meta(code):
    return BASE+'sources/2/series/'+code+'/metadata?format=json&per_page=5000'
COUNTRIES = BASE+'country?format=json&per_page=400'
URLS = {'economies':COUNTRIES, **{code:url(code) for code in IDS}, **{code+'.meta':meta(code) for code in IDS}}
def read(key, cache):
    file=cache/key if cache else None
    if file and file.exists(): raw=file.read_bytes()
    else:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(URLS[key],timeout=22) as req: raw=req.read()
                json.loads(raw)
                break
            except Exception:
                if attempt==2:raise
                time.sleep(1+attempt)
        if file:file.write_bytes(raw)
    print(key, len(raw), flush=True)
    return json.loads(raw),dict(url=URLS[key],sha256=hashlib.sha256(raw).hexdigest())
def fetch(cache):
    if cache:cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(4) as p: return dict(zip(URLS,p.map(lambda k:read(k,cache),URLS)))

REGIONS={'LCN':'拉丁美洲與加勒比海','MEA':'中東、北非、阿富汗及巴基斯坦','SSF':'撒哈拉以南非洲','ECS':'歐洲與中亞','EAS':'東亞及太平洋地區','SAS':'南亞','NAC':'北美洲'}
CREDIT='World Bank, World Development Indicators, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ + https://data.worldbank.org/summary-terms-of-use 。GeoTeachAI 按經濟體、年份配對與中文化。原供稿方及各指標授權見 profiles/sources.json。保留署名與附加條款，不暗示背書。'
LIMIT='經濟體不等於主權國家，分區依世界銀行。空白與 null 是缺值。名目美元未調物價，都市定義可異。只比較共同有值年份，顯著變化須回查原表與統計口徑。'
def write(name, obj):
    (ROOT/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf-8')

def metadata(content,code):
    assert content['pages']==1
    group=content['source'][0]
    assert group['id']=='2'
    series=group['concept'][0]['variable'][0]
    assert series['id']==code
    m={r['id']:r['value'] for r in series['metatype']}
    assert m['License_Type']=='CC BY-4.0' and m['Dataset']=='WB_WDI' and m['Source']
    return {f:m[f] for f in ('IndicatorName','Longdefinition','Source','License_Type','License_URL')}

def validate_value(code,v):
    if v is None:return
    assert isinstance(v,(float,int)) and math.isfinite(v) and v>=0
    if '（%）' in IDS[code]:assert v<=100
    if code=='SP.POP.TOTL':assert int(v)==v and v>0

def build(cache):
    raw=fetch(cache)
    (ctheader,ctrows),_=raw['economies']
    assert ctheader['pages']==1 and len(ctrows)==ctheader['total']
    countries={r['id']:r for r in ctrows if r['region']['value'].strip()!='Aggregates'}
    names=json.loads((ROOT/'names.json').read_text(encoding='utf-8'))
    assert names.keys()==countries.keys()
    fields={}
    lookup={}
    versions=set()
    for code,zh in IDS.items():
        m=metadata(raw[code+'.meta'][0],code)
        (header,rows),_=raw[code]
        assert header['pages']==1 and header['sourceid']=='2' and len(rows)==header['total']
        versions.add(header['lastupdated'])
        fields[code]=dict(label=zh,api=url(code),metadata=meta(code),**m)
        for row in rows:
            assert row['indicator']['id']==code
            cid=row['countryiso3code']
            if cid not in countries:continue
            assert row['country']['id']==countries[cid]['iso2Code']
            year=int(row['date'])
            v=row['value']
            validate_value(code,v)
            key=(cid,year,code)
            assert year in YEARS and key not in lookup
            lookup[key]=v
    assert len(versions)==1 and len(lookup)==len(names)*len(IDS)*len(YEARS)
    version=versions.pop()
    write('sources.json',dict(version=version,credit=CREDIT,fields=fields,
         responses={k:v[1]for k,v in raw.items()}))
    cards=[]
    for cid,zh in sorted(names.items()):
        ident='REG'+cid
        economy=countries[cid]
        region=REGIONS[economy['region']['id']]
        source=BASE+'country/'+cid+'/indicator/'+';'.join(IDS)+'?source=2&date=2010:2024&format=json&per_page=200'
        vals=[]
        for year in YEARS:
            cells=[lookup[cid,year,c] for c in IDS]
            assert sum(v is not None for v in cells)>=4
            vals.append([year,*cells])
        record=dict(id=ident,title=f'{zh}（{cid}）｜人口、土地利用、電力與經濟',name=zh,code=cid,region=region,period='2010–2024',unit='人、人／平方公里、%、每名女性生育數、當年美元；分欄比較',source=source,license=CREDIT,limit=LIMIT,csv='profiles/'+ident+'.csv',json='profiles/'+ident+'.json',count=len(vals))
        cards.append(record)
        write(ident+'.json',dict(**record,english=economy['name'],version=version,fields=['year',*IDS],labels=['年份',*IDS.values()],rows=vals))
        with (ROOT/(ident+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            out=csv.writer(f)
            out.writerow(['經濟體','代碼','年份',*IDS.values(),'WDI 版本','原始來源','權利與修改'])
            out.writerows([zh,cid,*row,version,source,CREDIT] for row in vals)
    write('index.json',cards)

def check():
    read=lambda f:json.loads((ROOT/f).read_text(encoding='utf-8'))
    cards=read('index.json')
    sources=read('sources.json')
    assert len(cards)==len(set(c['code'] for c in cards))==len(read('names.json'))
    assert all(s['License_Type']=='CC BY-4.0' for s in sources['fields'].values())
    observed=0
    for c in cards:
        doc=read(c['id']+'.json')
        assert all(doc[k]==v for k,v in c.items())
        assert doc['fields']==['year',*IDS] and doc['labels']==['年份',*IDS.values()]
        with (ROOT/(c['id']+'.csv')).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
        assert rows[0][2:-3]==doc['labels']
        assert len(rows)-1==len(doc['rows'])==c['count']==len(YEARS)
        for y,rec,row in zip(YEARS,rows[1:],doc['rows']):
            assert rec[:2]==[c['name'],c['code']] and rec[-3:]==[sources['version'],c['source'],CREDIT]
            assert len(row)==len(IDS)+1 and row[0]==y
            assert rec[2:-3]==['' if v is None else str(v) for v in row]
            for code,v in zip(IDS,row[1:]):
                validate_value(code,v)
                observed+=int(v is not None)
            assert row[3]+row[4]<=100
    print(len(cards),'economies,',len(cards)*len(YEARS),'rows,',observed,'values,',len(cards)*len(YEARS)*len(IDS)-observed,'missing')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if not args.check:build(args.cache)
    check()
