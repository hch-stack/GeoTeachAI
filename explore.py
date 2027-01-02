"""Static question paths and canonical, allow-listed plot aliases. Run after text_atlas."""
import hashlib, json, re
from pathlib import Path
from html import escape
from collections import defaultdict
from text_atlas import RULE

BASE = 'https://hch-stack.github.io/GeoTeachAI/'
OUT = Path('explore')
TOPICS = [
 ('老年人有多少？哪裡老化較明顯？','高齡化 老人 銀髮族 老年人口 65歲 扶養比 扶老 年齡結構 遷入 遷出 社會增加 淨遷移 出生 死亡 自然增減 鄉鎮','比較人口與遷移','explore/towns.html'),
 ('一個縣市內，哪些區住的人多？','總人口 戶籍人口 人口數 點子圖 行政區','選縣市與圖種','maps/'),
 ('哪些地方種得多？','作物 農業 耕作 種植面積 公頃 收量 產量 甘藷 地瓜 稻米','查作物、面積與收量','explore/farm.html'),
 ('各國的人平均活多久？','壽命 餘命 出生時平均預期壽命 歲','查出生時平均餘命','maps/C29.html'),
 ('一個國家的指標如何變化？','婦女 生育 小孩 總生育率 都市化 城市化 GDP 國內生產毛額 折線圖 歷年','選國家與歷年指標','digest/lines.html'),
 ('能源消費中有多少來自再生能源？','綠能 再生能源 最終能源消費占比 非發電占比','查最終能源消費占比','digest/WB-EG.FEC.RNEW.ZS.html'),
 ('下雨天數多的月份，雨量一定多嗎？','氣象站 雨日 月雨量 降水 氣候 最濕 雨季','比較測站與月份','explore/rain.html'),
 ('沿途地勢起伏有多大？','高程 剖面 地形 山脈 海盆 海底 最高點 最低點 高差','查剖面取樣極值','explore/relief.html'),
 ('其他教學主題','地理資料 來源 資料卡','瀏覽全庫輕量版','digest/')]
def read(path):
    return json.loads(Path(path).read_text())

def key(url):
    if not url.startswith(BASE) or not url[len(BASE):].startswith(('?id=', 'stats.html?map=', 'core.html?id=')):
        raise ValueError(url)
    return hashlib.sha256(url.encode()).hexdigest()[:12]

def links():
    for x in read('api/stat-all.json').values():
        yield x['url']
    for batch in read('core/index.json')['batches']:
        for card in read(batch['url'].removeprefix(BASE)):
            yield from card['charts'].values()
    for v in read('api/tables.json')['tables']:
        for route in read(v['packet'].removeprefix(BASE))['routes']:
            yield route['url']

def a(label,url):
    return f'<a href="{escape(url)}">{escape(label)}</a>'

def page(name,title,body):
    (OUT/(name+'.html')).write_text(f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}｜GeoTeachAI</title><link rel="stylesheet" href="style.css">
<main><nav><a href="../">GeoTeachAI</a> / <a href="./">依問題找資料</a> / <a href="../curriculum.html">課綱</a></nav>
<h1>{title}</h1>{body}</main></html>''')

def dataset(k):
    files = [Path(f'answers/{k}.txt'), *sorted(Path('answers').glob(k+'--*.txt'))]
    rows=[]
    for f in files:
        header,table=f.read_text().split(RULE+'\n')
        rows.extend(line.split('\t') for line in table.splitlines()[1:])
    assert len(rows)==int(re.search(r"· ([0-9]+) 筆",header)[1]),k
    return header,rows

def chart(label,url):
    return a(label,url)+' '+a('短連結',BASE+'go.html?c='+key(url))

def plots(k):
    header,_=dataset(k)
    return ' · '.join(chart(*s[7:].rsplit(' ',1)) for s in header.splitlines() if s.startswith('Python '))

def towns():
    from library_contract import registration_months
    years=range(2018,2026)
    nav='　'.join(a(str(y),BASE+f'explore/{y}.html') for y in years)
    page('towns','鄉鎮人口與遷移',f'<p>先選年份，再選縣市。每年涵蓋全臺 368 個鄉鎮市區。</p><p>{nav}</p><p>比較人口老化時，同時看 65 歲以上人數與占總人口的比例。比較遷移時，留意全年登記次數與年底人數的差別。</p>')
    for year in years:
        age,flow=f'AGE{year}',f'TWA{year}'
        ah,ar=dataset(age)
        fh,fr=dataset(flow)
        downloads=[]
        for header,label in [(ah,'年底分齡人口'),(fh,'全年人口登記')]:
            url,=[s.rsplit(' ',1)[1] for s in header.splitlines() if s.startswith('全臺鄉鎮市區 CSV ')]
            assert url.startswith(BASE+'library/data/') and Path(url.removeprefix(BASE)).is_file()
            downloads.append(a(label,url))
        csv_links=f'<p>下載 {year} 年全臺鄉鎮市區 CSV　'+' · '.join(downloads)+'</p>'
        other={r[1]:r for r in fr}
        assert len(other)==len(fr)==len(set(r[1] for r in ar))==len(ar)==368
        counties=defaultdict(list)
        workers=defaultdict(int)
        for r in ar:
            f=other[r[1]]
            assert r[:3]==f[:3] and int(r[2])==year
            pop,kids,working,old=map(int,r[3:7])
            birth,death,natural,arrive,leave,net=map(int,f[3:])
            assert kids+working+old==pop and birth-death==natural and arrive-leave==net
            assert abs(old*100/pop-float(r[7]))<=.005001 and abs((kids+old)*100/working-float(r[8]))<=.005001
            workers[r[0][:3]]+=working
            counties[r[0][:3]].append([r[0],pop,old,r[7],r[8],natural,net,birth,death])
        assert len(counties)==22
        fields={'77132':'年底人口與年齡','131138':'出生與死亡','77140':'出生與死亡','77144':'戶籍遷移'}
        months=registration_months(year)
        if len(months)>1:
            for url,period in months.items():
                code=url.rsplit('/',1)[-1]
                span=f'{period[0]} 至 {period[-1]}' if len(period)>1 and period==list(range(period[0],period[-1]+1)) else '、'.join(map(str,period))
                fields[code]+=f'（{span} 月）'
        sources=' · '.join(a(fields[code]+' '+code,u) for u in sorted(set(re.findall(r'來源 (https://\S+)',ah+fh))) for code in [u.rsplit('/',1)[-1]])
        top=f'<p>{nav}</p><p>內政部戶籍登記 · {sources} · 政府資料開放授權條款第 1 版。同一機關不同表，不能當成獨立查證。</p>'
        top+=f'<p>{a("全臺年底年齡結構",BASE+"digest/"+age+".html")}　{plots(age)}</p><p>{a("全臺全年登記",BASE+"digest/"+flow+".html")}　{plots(flow)}</p>'
        top+='<p>高齡占比為 65 歲以上占總人口百分比。扶養比為每百名 15–64 歲人口對應的幼年與高齡人數。自然增減為出生減死亡，淨遷移為遷入減遷出，含初設戶籍，可重複登記。兩者相加未必等於年底人口變化。</p>'
        top+='　'.join(a(c,f'{year}-{c}.html') for c in counties)
        page(str(year),f'{year} 年鄉鎮人口與遷移',top+csv_links)
        shared=top
        for i,(c,rows) in enumerate(counties.items()):
            charts=[(line.split(' ',1)[1].rsplit(' ',1)) for line in (ah+'\n'+fh).splitlines() if line.startswith('Python ')]
            local=' · '.join(a(c+' · '+label,url+'&county='+c) for label,url in charts)
            total,old,net,births,deaths=[sum(r[j] for r in rows) for j in (1,2,6,7,8)]
            work=workers[c]
            dep=(total-work)*100/work
            top=(f'<p>{c}合計　年底戶籍人口 {total:,} 人，65 歲以上 {old:,} 人（{old*100/total:.2f}%）。'
                 f'扶養比 {dep:.2f}，由幼年與高齡共 {total-work:,} 人除以 15 至 64 歲人口 {work:,} 人後乘 100。</p>')
            flow_note=(f'<p>全年出生登記 {births:,} 人、死亡登記 {deaths:,} 人、淨遷移 {net:,} 人。全縣市依人數合計後計算。'
                 '未提供年中人口，不能據此計算粗出生率。</p>')
            top+=csv_links
            top+=f'<p>只畫{c}鄉鎮市區（瀏覽器需開啟 JavaScript） · {local}</p><p>內政部戶政司 · {sources}。出生與死亡按登記年計，並非發生年。逐月原表核對僅涵蓋出生與死亡，未核對遷移。高齡占比為年底 65 歲以上戶籍人口除以年底戶籍人口。</p>'
            top+=f'<p>下載後，請在名稱欄（name）篩選開頭為「{c}」的資料，代碼欄（code）請保留前導零。</p>'+flow_note
            if year==2025 and c=='臺中市':
                top+=a('現成高齡占比圖',BASE+'C49.svg')+' · '+a('黑白版',BASE+'C49-bw.svg')
            top+=f'<h2 id="c{i}">{c}</h2><div class="scroll"><table><caption>{year} 年 · 人口以人計，全年按登記數計</caption><tr>'+''.join('<th>'+s+'</th>' for s in ['行政區','年底人口','65歲以上','高齡占比%','扶養比','自然增減','淨遷移','出生登記','死亡登記'])+'</tr>'
            top+=''.join('<tr>'+''.join(f'<td>{x}</td>' for x in r)+'</tr>\n' for r in rows)+'</table></div>'
            page(f'{year}-{c}',f'{year} 年{c}人口與遷移',top+'<details><summary>全臺製圖、其他縣市與說明</summary>'+shared+'</details>')

def samples():
    sections=[]
    for path in sorted(Path('answers').glob('NAT???.txt')):
        k=path.stem
        h,rows=dataset(k)
        title=next(x for x in h.splitlines() if x.endswith(' · '+k))
        lo=min(rows,key=lambda x:float(x[-1]))
        hi=max(rows,key=lambda x:float(x[-1]))
        def point(r):
            return f'{r[-1]} 公尺（經度 {r[0]}°，緯度 {r[1]}°）'
        sections.append(f'<article>{a(title,BASE+"digest/"+k+".html")}<br>最低 {point(lo)} · 最高 {point(hi)} · 高差 {int(hi[-1])-int(lo[-1])} 公尺<br>{len(rows)} 點 · {plots(k)}</article>')
    note='<p><a href="https://doi.org/10.25921/fd45-gt74">NOAA NCEI ETOPO 2022</a> · CC0 · EGM2008 · 0.25° 格心，含冰面與海底。僅限沿線樣點，不能當成實際峰頂或最深處。並列時列第一點。西經與南緯用負值。</p>'
    catalog=[]
    for i in range(0,len(sections),18):
        group=f'relief-{i//18+1}'
        for n,section in enumerate(sections[i:i+18],1):
            name=re.search(r'>([^<>]+)</a>',section)[1]
            catalog.append(a(name,group+'.html#n'+str(n))+'<br>')
        page(group,'沿線取樣高差',note+a('回到剖面目錄','relief.html')+''.join(section.replace('<article>',f'<article id="n{n}">') for n,section in enumerate(sections[i:i+18],1)))
    page('relief','選擇地形剖面',note+''.join(catalog))
    rain=[]
    for path in sorted(Path('answers').glob('WX-*.txt')):
        k=path.stem
        h,rows=dataset(k)
        assert len(rows)==12 and '1991–2020' in h
        def peak(j):
            n=max(float(r[j]) for r in rows)
            return '、'.join(r[0] for r in rows if float(r[j])==n)+f' 月（{n}）'
        rain.append(f'<article>{a(h.splitlines()[0],BASE+"digest/"+k+".html")}<br>平均月降水量最多（毫米）{peak(1)} · 平均雨日最多（天）{peak(2)}<br>{plots(k)}</article>')
    page('rain','哪個月雨最多？','<p>NOAA NCEI GHCN-Daily v3 · Menne et al. (2012) · GeoTeachAI 整理 1991–2020 年完整觀測月，每月至少 27 年。雨日門檻為日降水量達 1 毫米。僅代表測站，非官方常年值。點站名查逐月資料與來源。</p>'+''.join(rain))

def publish():
    OUT.mkdir(exist_ok=True)
    Path('go').mkdir(exist_ok=True)
    routes=defaultdict(dict)
    for url in sorted(set(links())):
        code=key(url)
        shard=routes[code[:2]]
        assert code not in shard
        shard[code]=url[len(BASE):]
    for prefix,shard in routes.items():
        Path('go/'+prefix+'.json').write_text(json.dumps(shard,ensure_ascii=False,sort_keys=True,separators=(',',':')))
    print('Plot links',sum(map(len,routes.values())))
    world={}
    for batch in read('core/index.json')['batches']:
        if 'world' not in batch['url']:
            continue
        for card in read(batch['url'].removeprefix(BASE)):
            if card['group']=='world' and card['id'].startswith('WB-'):
                for year,url in card['charts'].items():
                    assert url==BASE+'core.html?id='+card['id']+'&plot='+year
                world[card['id']]=sorted(card['charts'])
    (OUT/'world-years.json').write_text(json.dumps(world,sort_keys=True,separators=(',',':')))
    towns()
    samples()
    farm=[a(read('api/tables/'+p.stem+'.json')['title'],BASE+'maps/'+p.name) for p in sorted(Path('maps').glob('FARM*.html'))]
    page('farm','作物種植面積與收量','<p>先選縣市或鄉鎮，再選指標與圖種。種植面積可重複計入不同期作。未列地區不能當成零。</p>'+''.join('<article>'+x+'</article>' for x in farm))
    intro='<p>選一句接近的問題，再找地區和年份。點資料名稱核對來源，點圖表名稱就能製圖。</p>'
    intro+='<label for="q">篩選問題</label> <input type="search" id="q" placeholder="例如 老化、雨日、地形"><p id="notice" role="status"></p>'
    cards=''.join(f'<article data-tags="{tags}"><strong>{title}</strong><br>{a(label,BASE+url)}</article>\n' for title,tags,label,url in TOPICS)
    rules='<p>引用時請列原始機關、資料年份、地區、單位與資料頁。只讀到本站整理值時請明說。先核對分母與年份，依完整原值算完再四捨五入。缺資料就標示缺漏，不能從部分列推論全體。製圖網址請直接複製，勿猜代碼。</p>'
    page('index','想探討什麼問題？',intro+cards+rules+'<script src="filter.js"></script>')
    (OUT/'topics.json').write_text(json.dumps([dict(question=q,aliases=t.split(),title=l,url=BASE+u) for q,t,l,u in TOPICS],ensure_ascii=False,indent=2))

if __name__=='__main__':
    publish()

def shortcuts():
    # Keep route choices close to the top of the HTML for truncated readers.
    annual=[]
    for year in range(2018,2026):
        k='TWA'+str(year)
        annual.append(a(str(year)+' 全年',BASE+'digest/'+k+'.html')+' '+a('淨遷移圖',BASE+'core.html?id='+k+'&plot=net_moves'))
    stations=[]
    for p in sorted(Path('answers').glob('WX-*.txt')):
        k=p.stem
        h,rows=dataset(k)
        name=h.split('｜')[0].split(' ')[0]+('機場' if 'AIRPORT' in h.split('｜')[0] else '')
        assert rows[0][0]=='1' and rows[6][0]=='7'
        stations.append(a(name,BASE+'digest/'+k+'.html')+' '+rows[0][2]+' / '+rows[6][2]+'天'+a('雨日圖',BASE+'core.html?id='+k+'&plot=wet_days'))
    return ('<details class="fastmaps"><summary>全年人口遷移與各站雨日</summary>'
            '<p>臺灣各鄉鎮全年淨遷移請讀 TWA 全年表，不能以 TWMI 單月替代。遷入減遷出，按戶籍登記計。</p>'
            +'<br>\n'.join(annual)+'<p>NOAA GHCN-Daily · 本站整理 1991–2020 年平均雨日，依序為 1 月 / 7 月。日降水量達 1 毫米才算雨日，不能混用其他門檻。點站名查全年各月雨量和雨日。</p>'
            +'<br>\n'.join(stations)+'</details>')
