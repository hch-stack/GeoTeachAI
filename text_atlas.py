"""Bounded text editions of the existing cards, for readers that lose href or JS."""
from source_policy import POLICY
from collections import defaultdict
from pathlib import Path
from html import escape
from core_build import read, base, save
from plain_tables import content, NOTES, LABELS

ROOT = Path('answers')
URL = base+'answers/'
LIMIT = 30000
ALIASES = {'WB-SP.POP.TOTL':'總人口（人）','WB-EG.ELC.ACCS.ZS':'用電人口比例 電力可及率',
 'WB-SP.URB.TOTL.IN.ZS':'都市化 都市人口比例 城市人口比例','WB-NY.GDP.PCAP.CD':'人均 GDP 現價美元',
 'WB-AG.LND.AGRI.ZS':'農地面積比例','WB-AG.LND.FRST.ZS':'森林面積比例',
 'WB-EG.FEC.RNEW.ZS':'再生能源消費比例','WB-SP.POP.65UP.TO.ZS':'高齡人口比例'}
RULE = '本站整理值與原站須分開標示。缺值不可當零。跨年先核對尺度、單位與定義。圖表請複製符合條件的完整網址。'
DIRECT = [
 ('各國年中人口 2010、2020、2024 與折線圖','population'), ('各國用電人口比例','WB-EG.ELC.ACCS.ZS'),
 ('臺灣縣市稻穀產量與面積','FARMRICEC'),('臺灣鄉鎮稻作','FARMRICET'),
 ('鄉鎮出生死亡、遷入遷出與淨遷移','TWA2025'),('鄉鎮扶養比與高齡占比','AGE2025'),
 ('鄉鎮高齡占比期初','AGE2018'),('各站 1、7 月降水與有效年數','rain'),
 ('巴西普查與年中估計','brazil'),('同站兩期月均溫（東京範例）','TB-JA000047662')]
def dest(key):
    return URL+key+'.txt'

def entry():
    pairs=[('全部問題與資料卡',URL+'index.txt')]+[(q,dest(k)) for q,k in DIRECT]
    return ('<details style="overflow-wrap:anywhere"><summary>AI 查資料與製圖｜純文字網址</summary>'+
            ''.join('<p>'+escape(q)+' <a href="'+u+'">'+u+'</a></p>' for q,u in pairs)+'</details>')

def write(key,text):
    assert len(text.encode())<=LIMIT,key
    assert Path(key).name==key
    (ROOT/(key+'.txt')).write_text('\n'.join(line.rstrip() for line in text.split('\n')))

def pages(key,head,lines,fields=''):
    # Reserve space for part counts, continuation URLs and column headers.
    room=LIMIT-len((head+fields).encode())-420
    chunks=[[]]
    left=room
    for line in lines:
        n=len(line.encode())+1
        assert n<=room,(key,n,room)
        if n>left:
            chunks.append([])
            left=room
        chunks[-1].append(line)
        left-=n
    names=[key]+[key+'--'+str(i+1) for i in range(1,len(chunks))]
    for i,chunk in enumerate(chunks):
        prefix=[head]
        if len(names)>1:
            span=''
            if fields.startswith('地區\t經濟體代碼'):
                codes=[r.split('\t')[1] for r in chunk]
                span=f'本頁代碼 {codes[0]} 至 {codes[-1]}。'
            prefix.insert(0,f'第 {i+1}/{len(names)} 頁，本頁 {len(chunk)} 筆。'+span+'未讀完不可作全體排名。首頁 '+dest(key))
            if i+1<len(names):prefix.insert(1,'下一頁 '+dest(names[i+1]))
        write(names[i],'\n'.join(prefix+([fields] if fields else [])+chunk)+'\n')
    return names

def clean(v):
    return '缺值' if v is None or v=='' else str(v).replace('\t',' ').replace('\n',' ').replace('\r',' ')

def publish():
    from library_contract import restrictions
    ROOT.mkdir(exist_ok=True)
    idx=read('core/index.json')
    groups=dict(idx['groups'])
    directory=defaultdict(list)
    registry={}
    shortcuts=[]
    countries={r[0][3:]:r[4].split('（')[0] for r in read('core/search.json') if r[2]=='profiles'}
    economies=read('library/data/world/economies.json')
    from digest import Digest
    digest=Digest(groups)
    import wdi47
    def register(k,g,theme,title,head,cols,rows,charts,download=None):
        digest.card(k,g,theme,title,head,cols,rows,charts,clean)
        if download:
            head=[*head, "全臺鄉鎮市區 CSV "+download]
        assert k not in registry
        header='\n'.join([title+' · '+k,*filter(None,head),RULE])
        names=pages(k,header,('\t'.join(map(clean,row)) for row in rows),'\t'.join(map(clean,cols)))
        registry[k]=dict(url=dest(k),rows=len(rows),pages=len(names),group=g)
        directory[g].append((theme,title+' '+('數值' if rows else '來源指引')+' '+dest(k)))
    for batch in idx['batches']:
        for c in read(batch['url'].removeprefix(base)):
            k,g=c['id'],c['group']
            d=read(c['json'].removeprefix(base))
            cols,rows=content(c,d)
            if g=='world':
                cols=['地區']+cols
                rows=[[countries.get(r[0],economies[r[0]])]+r for r in rows]
            if c.get('comparison'):
                cols=['月','1961–1990 °C','1991–2020 °C','後期減前期 °C','前期有效年','後期有效年']
                rows=c['comparison']['rows']
            title=(ALIASES.get(k,'')+' '+c['title']).strip()
            head=[c['period']+' · '+c['unit']+' · '+str(len(rows))+' 筆',c['limit'],NOTES[g],c['license'],
                  *['來源 '+url for url in c.get('sources',[c['source']])], '完整資料 '+c['html']]
            if g=='world':
                z=wdi47.LABELS[k]
                title=z['zh']+' ｜ '+c['title']
                head[0]=c['period']+' · '+str(len(rows))+' 筆'
                if 'note' in z:head.insert(1,z['note'])
            if g in ('annual','ages'):
                head.append('只畫單一縣市各區時，請在下列 Python 網址末尾加 &county=完整縣市名，例如 &county=臺南市 。人數用分級符號圖。縣市連結 '+base+'shelf/local/'+k+'.txt')
            if 'lat' in c:head.append(f"緯度 {c['lat']} 經度 {c['lon']}")
            if isinstance(d,dict):
                head.extend(str(d[f]) for f in ['definition','credit','method','limitations'] if d.get(f))
            if c.get('paired_id'):head.append('同站另一期 '+dest(c['paired_id']))
            if not c['charts']:
                import wdi49
                if k in wdi49.EXTRA:head.append('瀏覽器 Python 製圖與限制 '+base+'quick/'+k+'.html')
                else:head.append('此表無預設製圖連結。先確認資料適用性，切勿虛構本站網址。')
                if k=='WB-SP.POP.TOTL':head.append('2010–2024 各國人口折線圖 '+dest('population'))
            for field,url in c['charts'].items():
                head.append('Python '+c.get('indicators',{}).get(field,LABELS.get(field,field))+' '+url)
            register(k,g,c['theme'],title,head,cols,rows,[(line.rsplit(' ',1)[0],line.rsplit(' ',1)[1]) for line in head if line and line.startswith('Python ')],
                     download=c['csv'] if g in ('ages','annual') else None)
    for topic in read('index.json')['topics']:
        groups['original-'+Path(topic['file']).stem]=topic['topic']
    import map_finder
    stat=defaultdict(list)
    for r,title in map_finder.descriptions():
        stat[r['id']].append(title+'\n'+r['url'])
    packets={v['card'] for v in read('api/tables.json')['tables']}
    for k,c in read('api/cards.json').items():
        g='original-'+c['topic']
        head=['本站 '+c['url'],*['來源 '+u for u in c['links']],c.get('terms'),restrictions(k,c.get('limit'))]
        cols,rows=[],[]
        if k=='G-WB5104':
            cols=['經濟體','代碼','欄位年份','長期平均毫米／年']
            rows=read('api/G-WB5104.json')
            head.extend(['World Bank WDI · FAOSTAT · CC BY 4.0 · 節錄。2022 欄非單年實測。',base+'rain.html',*stat[k]])
        elif k in packets:
            d=read('api/tables/'+k+'.json')
            cols,rows=d['fields'],d['rows']
            head.extend([str(d['period'])+' · '+str(d['unit'])+' · '+str(len(rows))+' 筆',d['credit']])
            links=stat[k]+['Python '+v['title']+' '+v['url'] for v in d['routes']]
            if stat[k]:
                head.append(map_finder.TIP+'\n'+map_finder.GUIDE)
            if sum(len(l.encode()) for l in links)>9000:
                pages('plots-'+k,c['title'],links)
                head.append('所有製圖網址 '+dest('plots-'+k))
                links=links[:2]
            head.extend(links)
            if k.startswith('FARM'):shortcuts.append(c['title']+' '+dest(k))
        else:
            head.insert(0,'來源指引，本站此頁無數值。請讀原站取得資料，無法取用請說明，勿推估。')
        charts=[tuple(line.split('\n',1)) for line in stat[k]]
        if k in packets:
            charts.extend((v['title'],v['url']) for v in d['routes'])
        register(k,g,'',c['title'],head,cols,rows,charts)
    digest.finish()
    assert set(registry)==set(read('tables/cards.json'))
    save(ROOT/'cards.json',registry)
    for p in sorted(Path('quickdata').glob('*.json')):
        if p.stem=='index':continue
        short=read(p)
        pages(p.stem,'\n'.join([short['title'],short['note'],*[k+' '+v for k,v in short['links'].items()]]),
              ('\t'.join(map(clean,row)) for row in short['rows']), '\t'.join(short['fields']))
    pop=read('comparedata/population.json')
    pages('population',pop['limit']+'\n'+pop['credit']+'\n來源 https://data.worldbank.org/indicator/SP.POP.TOTL\n逐國來源 '+pop['html'],
          ('\t'.join(map(str,row[:7])) for row in pop['profiles']['rows']+pop['regions']['rows']),
          '\t'.join(pop['fields'][:6]+['Python 折線圖']))
    b=read('comparedata/brazil.json')
    write('brazil',b['title']+'\n'+RULE+'\n普查與年中估計口徑不同。僅世界銀行折線圖 '+b['chart']+'\n'+b['html']+'\n'+'\n'.join('\t'.join(map(clean,row)) for row in [b['fields'],*b['rows']]))
    guide=['GeoTeachAI｜依教師提問找原值、來源與 Python 圖表','地圖先查指標頁，同頁附實際數值、原始來源與完整製圖連結 '+base+'maps/','全庫輕量版 '+base+'digest/',RULE,map_finder.TIP,map_finder.GUIDE,
           '同年比較用同一指標。跨年變化量＝期末減期初，正基期的變化率＝變化量除以期初乘 100%。占比之差用百分點。不能由共同變化推論因果。',
           '站內不足先外查原表，無法連網請貼原值 '+base+'handoff.html', '已知卡號可用 '+URL+'cards.json']
    for q,k in DIRECT:
        guide.append(q+' '+dest(k))
        if k=='TWA2025':
            guide.extend(map_finder.GUIDES)
            guide.append(POLICY)
    guide.extend(['看地形起伏、平原與山脈高差？沿剖面比較距離和高程，樣點不代表山峰高度。 '+dest('topic-nature'),
                  '某城市哪月最熱？用測站月均溫，依英文國名與站名查。 '+dest('topic-climate'),
                  '以前比現在冷嗎？同站同月比較兩期均溫與有效年數。 '+dest('topic-baseline'),
                  '降水與雨日怎麼比較？同期間分開看月總量與達標天數。 '+dest('rain'),
                  '某國人口、土地利用、電力與經濟有何變化？按地區查國家歷年表。 '+dest('topic-profiles'),
                  '比較各地區農業規模時，種植面積、收量與單位面積產量要分開。請勿把縣市與鄉鎮相加。'])
    guide.extend(q+' '+dest(k) for k,q in ALIASES.items())
    guide.extend(shortcuts)
    guide.extend(('年底高齡占比、扶養比 ' if k.startswith('AGE') else '全年出生死亡、淨遷移 ')+k[-4:]+' '+dest(k) for k in registry if k.startswith(('AGE20','TWA20')))
    guide.extend(c+' 人口變化 '+dest(Path(u).stem) for c,u in read('quickdata/index.json').items() if c.endswith(('縣','市')))
    for g,label in groups.items():
        items=directory[g]
        if not items:continue
        guide.append(label+' '+dest('topic-'+g))
        bundles=defaultdict(list)
        for theme,line in items:bundles[theme].append(line)
        lines=[]
        for n,(theme,records) in enumerate(bundles.items()):
            if len(items)>200 and theme:
                code='section-'+g+'-'+str(n)
                pages(code,label+' '+theme,records)
                lines.append(theme+' '+dest(code))
            else:lines.extend(records)
        pages('topic-'+g,label,lines)
    write('index','\n'.join(guide)+'\n')
