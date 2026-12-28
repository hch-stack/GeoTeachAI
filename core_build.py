"""Build the catalog from the local library in this repository."""
import csv,gzip,json,hashlib,re
from pathlib import Path
from collections import defaultdict,Counter
from urllib.parse import quote
base='https://hch-stack.github.io/GeoTeachAI/'
out=Path('core')
def read(file):return json.loads(Path(file).read_bytes())
def raw(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def save(file,o):Path(file).write_bytes(raw(o))
def digest(b):return hashlib.sha256(b).hexdigest()
groups={'nature':'自然地理剖面','climate':'世界測站氣溫','taiwan':'臺灣鄉鎮','profiles':'各國與地區','world':'世界指標','baseline':'歷史測站氣溫 1961–1990','regions':'世界區域統計','annual':'臺灣鄉鎮全年統計','ages':'臺灣鄉鎮年齡結構','weather':'世界降水與氣溫','weatherplus':'亞洲降水與氣溫增補','cases':'河川、地質、農業與文化算例'}
indicators={'EN.POP.DNST':'人口密度','AG.YLD.CREL.KG':'穀物單位面積產量','ER.H2O.INTR.PC':'人均內部淡水資源','SP.DYN.TFRT.IN':'總生育率','NY.GDP.PCAP.CD':'人均 GDP','EG.USE.ELEC.KH.PC':'人均用電量'}
keywords={'forest':'森林','arable':'耕地','agricultur':'農業','water':'水資源','age':'','urban':'都市','electric':'電力','unemployment':'失業','population':'人口','land area':'土地面積','female':'女性','migration':'遷移','rural':'鄉村','school':'教育','carbon':'碳排放','emission':'排放','energy':'能源','trade':'貿易','food':'糧食','GDP':'國內生產毛額','65 and above':'高齡','internet':'網路','birth':'出生','industry':'工業','manufacturing':'製造業','mortality':'死亡','natural resources':'自然資源','life expectancy':'平均餘命','renewable':'再生能源','inflation':'通膨','poverty':'貧窮','rainfall':'降水','cereal':'穀物'}
worldkeys={g[0] for g in read('geo/world.json') if not g[0].startswith('_')}
townkeys={g[0]:g[1] for g in read('geo/town.json')}
def plots(group,c,d):
    if group=='world':
        code=c['code']
        if not (code in indicators or ('%' in c['title'] and ('%' in c['unit'] or c['unit']=='Percentage') and 'LCU' not in c['title'])):return []
        return [year for j,year in enumerate(d['fields'][1:],1) if len({float(r[j]) for r in d['rows'] if r[0] in worldkeys and r[j]!=None})>=5 and sum(r[0] in worldkeys and r[j]!=None for r in d['rows'])>=30]
    if group=='baseline':return ['line','compare']
    if group=='cases':return []
    if group in ('weather','weatherplus'):
        assert [r[0] for r in d['rows']]==list(range(1,13))
        return ['climate','wet_days']
    if group in ('taiwan','annual','ages'):
        assert len(d)==368 and {r['code']:r['name'] for r in d}==townkeys and all(r['period']==c['period'] for r in d)
        if group=='ages':return ['senior_pct','dependency_ratio','age0_14','age15_64','age65','population']
        return [k for k in ['births','deaths','move_in','move_out','population','density','net_moves','natural_change'] if k in d[0]]
    if group in ('profiles','regions'):
        return [k for j,k in enumerate(d['fields'][1:],1) if sum(row[j]!=None for row in d['rows'])>=2]
    return ['line']
def build():
    out.mkdir(exist_ok=True)
    counts=Counter()
    ids=set()
    directory=[]
    search=[]
    fips=read('library/spatial/climate/fips.json')
    prior={r['paired_id']:r['id'] for r in read('library/spatial/baseline/index.json')}
    for group,label in groups.items():
        spatial=group in ['climate','nature','baseline','weather','weatherplus']
        root=Path('library')/('spatial' if spatial else 'data')
        remote=base+root.as_posix()+'/'
        batches=defaultdict(list)
        for c in read(root/group/'index.json'):
            theme=c.get('topic') or c['region']
            if group in ('climate','baseline'):theme=fips[theme]
            if group=='taiwan':theme={'TWVS':'出生與死亡','TWMI':'戶籍遷移','TWPD':'人口密度'}[c['id'][:4]]
            batches[theme].append(c)
        for theme,batch in sorted(batches.items()):
            size={'world':12,'taiwan':8}.get(group,40)
            for offset in range(0,len(batch),size):
                slug=group+'-'+str(len(directory)+1)
                cards=[]
                backup={}
                for c in batch[offset:offset+size]:
                    key=c['id']
                    assert key not in ids and c['source'].startswith('https://') and c['license'] and c['limit']
                    ids.add(key)
                    h={}
                    for ext in ('csv','json'):
                        data=(root/c[ext]).read_bytes()
                        h[ext]=digest(data)
                        backup[key+'.'+ext]=data.decode()
                    d=json.loads(data)
                    assert len(d if isinstance(d,list) else d['rows'])==c['count'] and c['count']>0
                    assert len(list(csv.reader(backup[key+'.csv'].splitlines())))-1==c['count']
                    choices=plots(group,c,d)
                    counts[group]+=1
                    counts['maps' if group in ('world','taiwan','annual','ages') else 'lines']+=len(choices)
                    url=base+'core.html?id='+quote(key)
                    record={**c,'group':group,'theme':theme,'csv':remote+c['csv'],'json':remote+c['json'],'sha256':h,'page':url,'html':base+'tables/'+key+'.html',
                            'charts':{col:url+'&plot='+quote(col) for col in choices}}
                    if group=='world':record['economies']=remote+'world/economies.json'
                    if group in ('profiles','regions'):record['indicators']=dict(zip(d['fields'][1:],d['labels'][1:]))
                    if group=='climate' and key in prior:record['paired_id']=prior[key]
                    if 'paired_id' in record:
                        pair=record['paired_id']
                        folder='climate' if group=='baseline' else 'baseline'
                        record['paired_page']=base+'core.html?id='+pair
                        record['paired_json']=remote+folder+'/'+pair+'.json'
                    if group=='baseline':
                        recent=read(root/'climate'/(pair+'.json'))
                        assert all(recent[k]==d[k] for k in ('station','lat','lon','fields'))
                        record['comparison']={'fields':['month','1961–1990_C','1991–2020_C','later_minus_earlier_C','early_n','late_n'],'rows':[]}
                        for (m,a,n),(mm,b,nn) in zip(d['rows'],recent['rows'],strict=True):
                            assert m==mm and min(n,nn)>=27
                            record['comparison']['rows'].append([m,a,b,round(b-a,2),n,nn])
                    cards.append(record)
                    words=''
                    if group=='world':
                        words=indicators.get(c['code'],'')+' '+' '.join(v for k,v in keywords.items() if k.lower() in c['title'].lower())
                    if group in ('profiles','regions'):words='人口 農地 森林 電力 都市 生育率 GDP'
                    if group in ('climate','baseline'):words=c['period']+' 氣候 月均溫'
                    if group=='ages':words='高齡化 老化 老年 幼年 工作年齡 扶養比 人口結構'
                    if group in ('weather','weatherplus'):words='降水量 降雨量 雨日 氣候圖 日最高溫 日最低溫'
                    if group=='annual':words='年度 人口動態 戶籍 遷入 遷出 出生 死亡 自然增減 淨遷移'
                    if group=='regions':words=' '.join(d['labels'][1:])
                    search.append([key,slug,group,theme,c['title'],words])
                save(out/(slug+'.json'),cards)
                (out/(slug+'.bin')).write_bytes(gzip.compress(raw(backup),compresslevel=7,mtime=0))
                directory.append(dict(group=group,theme=theme,count=len(cards),first=cards[0]['id'],last=cards[-1]['id'],url=base+'core/'+slug+'.json'))
    save(out/'search.json',search)
    save(out/'index.json',dict(groups=groups,counts=counts,search=base+'core/search.json',format=['id','batch','group','theme','title','keywords'],rules='先按主題開啟批次 url，或由 search 找 id，開啟 core/{batch}.json。讀取卡片 json 或 csv 取得原值，檢查 period、unit、limit、source。charts 為已設定瀏覽器 Python 網址，原樣提供。無圖不要猜。world 鍵為年份，taiwan、annual 為統計欄名，profiles、regions 為指標。paired_json 可比較同站不同時期的同月氣溫，兩期差值不能推斷成因。compare 為同站兩期疊圖，comparison 含後期減前期。climate 為降水與日高低溫圖，wet_days 為雨日。line 為剖面或測站月均溫。本站原檔與壓縮備份同源，不能當獨立佐證。',batches=directory))
    print(counts,len(directory))
if __name__=='__main__':build()
