"""Generate compact, script-free comparison packs from audited local snapshots."""
import json
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from html import escape

ROOT = Path('comparedata')
BASE = 'https://hch-stack.github.io/GeoTeachAI/'
HERE = BASE + 'comparedata/'
LIB = Path('library/data')
MAP = BASE+'core.html?id='
YEARS = range(2018,2026)


def read(file):
    return json.loads(Path(file).read_bytes())


def link(url,label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def table(fields, rows):
    return ('<div class="scroll"><table><thead><tr>' +
            ''.join('<th scope="col">'+escape(h)+'</th>' for h in fields) +
            '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+v+'</td>' for v in row)+'</tr>' for row in rows) +
            '</tbody></table></div>')


def write(slug, title, body, **payload):
    rec=dict(title=title,html=HERE+slug+'.html',json=HERE+slug+'.json')
    (ROOT/(slug+'.json')).write_text(json.dumps({**rec,**payload},ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf-8')
    nav=link(BASE,'GeoTeachAI')+'　'+link(HERE+'index.html','跨年與區域比較')+'　'+link(rec['json'],'讀取 JSON')
    (ROOT/(slug+'.html')).write_text(f"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · GeoTeachAI</title><link rel="stylesheet" href="../style.css">
<style>main{{max-width:1100px;margin:auto;padding:1rem}}.scroll{{overflow:auto}}th,td{{white-space:nowrap;text-align:right;padding:.6rem}}th:first-child,td:first-child{{position:sticky;left:0;background:#eef6f0;color:#123e40}}tr:nth-child(even){{background:#f5f9f6}}a{{line-height:2}}h1{{font-size:1.7rem}}h2{{font-size:1.25rem}}main{{overflow-wrap:anywhere}}</style></head>
<body><main><nav>{nav}</nav><h1>{escape(title)}</h1>{body}</main></body></html>""",encoding='utf-8')
    return rec


def rounded(number):
    return float(number.quantize(D('.01'),rounding=ROUND_HALF_UP))


def towns():
    by_code={}
    cards={row['period']:row for row in read(LIB/'annual/index.json')}
    fields=['年度','年底戶籍人口','0–14歲','15–64歲','65歲以上','高齡占比 %','扶養比','出生','死亡','自然增減','遷入','遷出','淨遷移']
    refs={}
    for year in YEARS:
        y=str(year)
        age=read(LIB/f'ages/AGE{y}.json')
        annual=read(LIB/f'annual/TWA{y}.json')
        move={x['code']:x for x in annual}
        assert len(age)==len(annual)==len(move)==len({x['code'] for x in age})==368
        refs[y]=dict(sources=['https://data.gov.tw/dataset/77132',*cards[y]['sources']],
                     files=[BASE+f'library/data/ages/AGE{y}.json',BASE+f'library/data/annual/TWA{y}.json'],
                     charts={k:MAP+card+y+'&plot='+k for card,k in [('AGE','senior_pct'),('AGE','dependency_ratio'),('TWA','natural_change'),('TWA','net_moves')]})
        for x in age:
            code=x['code']
            m=move[code]
            name,rows=by_code.setdefault(code,(x['name'],[]))
            assert name==x['name']==m['name'] and y==x['period']==m['period']
            pop,a,b,c=[x[k] for k in ['population','age0_14','age15_64','age65']]
            assert pop==a+b+c and x['senior_pct']==rounded(D(100*c)/pop)
            assert x['dependency_ratio']==rounded(D(100*(a+c))/b)
            assert m['natural_change']==m['births']-m['deaths']
            assert m['net_moves']==m['move_in']-m['move_out']
            rows.append([year,pop,a,b,c,x['senior_pct'],x['dependency_ratio'],m['births'],m['deaths'],m['natural_change'],m['move_in'],m['move_out'],m['net_moves']])
    assert len(by_code)==368
    notes=('人口單位為人。年底高齡占比為 65 歲以上人口除以總人口乘 100，扶養比為每百名 15–64 歲人口對應的幼年與高齡人口。'
           '兩期百分點差由未取整占比計算。出生與死亡、遷入與遷出分別按全年登記數相減，遷入含初設戶籍。'
           '戶籍人口與實住人口可能不同。各表皆來自內政部戶政司，跨表勾稽無法代替獨立觀測。'
           '當年淨遷移不能證明青年外移造成多年老化。跨年須注意界線異動，地圖統一採 2025 年界線。')
    credits='內政部戶政司 · 政府資料開放授權條款第 1 版 · GeoTeachAI 按八碼鄉鎮代碼彙整'
    sources=sorted({url for item in refs.values() for url in item['sources']})
    foot='<p>'+credits+'</p><p>'+ '　'.join(link(url,'資料集 '+url.rsplit('/',1)[1]) for url in sources)+'</p>'
    maps=table(['年度','高齡占比','扶養比','自然增減','淨遷移'],[[y]+[link(url,'全臺地圖') for url in r['charts'].values()] for y,r in refs.items()])
    result=[]
    for code,(name,rows) in sorted(by_code.items()):
        assert len(rows)==8
        start,end=rows[0],rows[-1]
        change=rounded(100*(D(end[4])/end[1]-D(start[4])/start[1]))
        delta=dict(population=end[1]-start[1],age65=end[4]-start[4],senior_percentage_points=change)
        summary=f"2018 至 2025 年底，高齡占比由 {start[5]}% 變為 {end[5]}%，變動 {change:+.2f} 個百分點。總人口變動 {delta['population']:+} 人，65 歲以上人口變動 {delta['age65']:+} 人。"
        body=f'<p>{escape(name)} · {code}</p><p>{summary}</p>'+table(fields,[list(map(str,row)) for row in rows])+f'<p>{notes}</p><h2>對照其他鄉鎮</h2>'+maps+foot
        rec=write(code,name+'｜2018–2025 年人口、老化與遷移',body,name=name,code=code,fields=fields,rows=rows,change_2018_2025=delta,limit=notes,credit=credits,years=refs)
        result.append(dict(name=name,code=code,**rec))
    return result


def population():
    meta=read(LIB/'profiles/sources.json')
    notes=('世界銀行 WDI · SP.POP.TOTL 年中人口。單位為人，變化欄是 2024 減 2010。經濟體不等於主權國家。'
           '區域採世銀彙總，南亞按本版口徑，阿富汗與巴基斯坦列入中東北非組。世界、非洲次區與大區重疊，切勿把各列相加。'
           'API 與壓縮檔同屬 WDI，並非獨立來源。')
    fields=['地區','代碼','2010','2020','2024','變化（人）']
    html='<p>'+notes+'</p>'
    tables={}
    for group,heading,n in [('regions','世銀區域、次區及世界',10),('profiles','經濟體',217)]:
        display=[]
        data=[]
        for c in read(LIB/group/'index.json'):
            d=read(LIB/c['json'])
            j=d['fields'].index('SP.POP.TOTL')
            series={row[0]:row[j] for row in d['rows']}
            a,b,e=[series[y] for y in (2010,2020,2024)]
            assert all(isinstance(v,int) and v>0 for v in (a,b,e))
            chart=MAP+c['id']+'&plot=SP.POP.TOTL'
            row=[c['name'],c['code'],a,b,e,e-a]
            display.append([link(chart,c['name']),*map(str,row[1:])])
            data.append([*row,chart,c['source'],BASE+'library/data/'+c['json']])
            if c['code']=='BRA':brazil=d,series[2022],chart
        assert len(data)==n and len({r[1] for r in data})==n
        tables[group]=dict(version=d['version'],rows=data)
        html+=f'<h2>{heading} · {d["version"]}</h2>'+table(fields,display)
    html+='<p>點選地名可用 Python 畫出歷年人口折線圖。World Bank WDI · CC BY 4.0 · GeoTeachAI 篩選年份、計算差值。</p>'
    html+='　'.join([link(meta['fields']['SP.POP.TOTL']['api'],'原始 API'),link('https://databank.worldbank.org/data/download/WDI_CSV.zip','世銀原始壓縮檔（大檔）'),link(BASE+'library/data/profiles/sources.json','供稿與授權'),link(HERE+'brazil.html','巴西跨來源對照')])
    rec=write('population','217 個經濟體與 10 組區域人口比較',html,fields=fields+['chart','source','json'],credit=meta['credit'],limit=notes,**tables)
    d,wdi,chart=brazil
    census=read('api/R3901-summary.json')
    assert census['year']==2022 and sum(r[1] for r in census['rows'])==27
    total=sum(r[2] for r in census['rows'])
    notes=('IBGE 採已核對的 26 州與聯邦區五組小計之和。世銀採年中人口估計。兩值相差 '+str(wdi-total)+' 人（世銀減普查）。'
           '同年不保證基準日與估計方法一致，世銀也可能引用普查資料，不能據此判定哪個數據錯誤或當成獨立觀測。')
    fields=['來源','2022 年人口（人）','原始來源','本站資料']
    rows=[['IBGE 普查常住人口',total,census['source'],BASE+'api/R3901-summary.json'],['世界銀行年中估計',wdi,d['source'],BASE+'library/data/profiles/REGBRA.json']]
    body=table(fields,[[n,str(v),link(url,'查原表'),link(local,'本站快照')] for n,v,url,local in rows])
    body+='<p>'+notes+'</p><p>'+census['credit']+' · World Bank WDI CC BY 4.0 · '+link(chart,'年中人口折線圖')+'</p>'
    return rec,write('brazil','巴西 2022 年人口｜普查與年中估計',body,fields=fields,rows=rows,limit=notes,credit=[census['credit'],d['license']],chart=chart)


def publish():
    ROOT.mkdir(exist_ok=True)
    local=towns()
    world,bra=population()
    body='<h2>世界人口</h2>'+link(world['html'],'2010、2020、2024 年各國與區域人口，含印度、巴西及東部與南部非洲')+'<br>'+link(bra['html'],bra['title'])
    body+='<h2>臺灣鄉鎮 2018–2025</h2><p>選地名取得八年人口結構、扶養比、出生死亡與遷移登記。每頁可直接看表、下載 JSON 或開啟全臺地圖。</p>'
    for county in sorted({r['name'][:3] for r in local}):
        body+='<h3>'+county+'</h3><p>'+'　'.join(link(r['html'],r['name']) for r in local if r['name'].startswith(county))+'</p>'
    write('index','跨年與區域比較',body,population=world,brazil=bra,towns=local)


if __name__=='__main__':
    publish()
