"""Small, scope-first navigation derived only from declared routes."""
from source_policy import SHORT
from collections import defaultdict
from html import escape
from pathlib import Path
from core_build import base, read
from core_plot import TW_FIELDS
from stat_catalog import REGIONS, TERRAIN

ROOT = 'map-finder/'
# Keep established entry points connected to the same curated sources.
GUIDES = [
    '課綱、黑白及練習圖 '+base+'gallery/start.txt',
    '指標與製圖 '+base+'quick/start.txt',
    '各國外框與一級區界 '+base+'gallery/country.txt',
    '測站常年值 '+base+'inquiry/normal.csv',
    '作物種植面積與收量 '+base+'inquiry/1.txt',
    '地形剖面與原值 '+base+'gallery/relief.txt',
]
GUIDE = base+ROOT+'index.txt'
TIP = '若首頁截斷或只看到片段，先依範圍查精簡地圖目錄。每個網址獨立一行，不接標點。全球圖不能代替洲圖，分級符號圖不能代替點子圖。'
AREAS = dict(world='全球', **REGIONS, county='臺灣縣市', town='全臺鄉鎮市區')


def descriptions():
    kinds=read('api/stat-maps.json')['kinds']
    for key,r in read('api/stat-all.json').items():
        area=r['area']
        title=r['title'].removeprefix('世界各經濟體｜')
        label=AREAS.get(area,'')
        if r['kind']=='contour':
            west,south,east,north=r['box']
            title+=f'｜{r["credit"]}。西、南、東、北（度） {west}, {south}, {east}, {north}'
        yield r, ' '.join([r['year'],label,kinds[r['kind']],title])


def publish():
    root=Path(ROOT)
    root.mkdir(exist_ok=True)
    buckets=defaultdict(list)
    pages={}

    inline=[]
    atlas=read('spatial/atlas.json')['relief']
    for r,title in descriptions():
        k=r['id']
        area=r['area']
        if area in TERRAIN:
            slug='terrain'
            caption='地形等值線｜'+ '、'.join(v[0] for v in TERRAIN.values())
            source=atlas['source'][0]
            inline.append(title+'\n'+r['url'])
        else:
            slug=area if area in AREAS else 'local'
            caption=AREAS.get(area,'單一縣市內各鄉鎮市區｜人口')
            if area in ('county','town') and k.startswith('FARM'):
                slug+='-farm'
                caption+='農業｜種植面積、產量、點子圖、分級符號圖'
            source=base+'answers/'+k+'.txt'
        pages[slug]=caption
        buckets[slug].append(title+'\n'+r['url']+'\n原值與來源 '+source)
    pages['ages']='臺灣鄉鎮年齡結構｜幼年、青壯年、高齡人口、扶養比'
    for batch in read('core/index.json')['batches']:
        if batch['group']!='ages':continue
        for c in read(batch['url'].removeprefix(base)):
            rows=[c['period']+' 年底全臺鄉鎮市區 '+c['id'], '原值與來源 '+base+'answers/'+c['id']+'.txt']
            for key,url in c['charts'].items():
                rows.extend([TW_FIELDS[key],url])
            buckets['ages'].append('\n'.join(rows))
    guide=['GeoTeachAI｜Python 地圖，先選地區，再選年份與指標。',TIP,
           '核算請用原值與來源頁，列出實讀數值和原始機關網址。原站未開啟須明說。點子位置只供示意。']
    links=[]
    for slug,caption in pages.items():
        chunk=0
        text=''
        for row in buckets[slug]:
            if not text or len((text+row+'\n').encode())>23000:
                if text: file.write_text(text)
                chunk+=1
                file=root/f'{slug}-{chunk}.txt'
                url=base+str(file)
                text=caption+'｜'+TIP+'\n'
                guide.extend([caption+' '+str(chunk),url])
                links.append('<a href="'+url+'">'+escape(caption)+' '+str(chunk)+'</a>')
            text+=row+'\n'
        file.write_text(text)
        # Keep the original scope list together for readers with a short context.
        if slug=='town':
            guide.extend(GUIDES)
            guide.append(SHORT)
    # Supply valid fragments for each indicator to lightweight single-page readers.
    short=['統計地圖完整網址為 '+base+'stats.html?map= 加下列同列代碼及其允許的結尾。範圍代碼 '+
           '、'.join(v+'='+k for k,v in AREAS.items())]
    by_prefix=defaultdict(list)
    names={}
    for key,r in read('api/stat-all.json').items():
        if r['kind']=='contour':continue
        prefix,area=key.rsplit('-',1)
        assert area==r['area']
        by_prefix[prefix].append(area)
        names[prefix]=(r['title'] if prefix.startswith('FARM') else r['title'].split('｜')[-1]).replace(' · 分位數','')
    short.append('shade 分層設色圖、symbol 分級符號圖、dot 點子圖。中文縣市名請使用網址編碼。')
    for prefix,areas in by_prefix.items():
        short.append(names[prefix]+' '+prefix+'- 結尾 '+','.join(areas))
    ages=[r.splitlines() for r in buckets['ages']]
    shared=set.intersection(*(set(url.split('&plot=')[-1] for url in row[3::2]) for row in ages))
    short.extend(['全臺鄉鎮市區年齡結構，各年份資料代碼 '+', '.join(row[0].split()[-1] for row in ages),
                  '原表 '+base+'answers/{代碼}.txt',
                  '製圖 '+base+'core.html?id={代碼}&plot={選項}',
                  '選項 '+', '.join(TW_FIELDS[key]+'='+key for key in sorted(shared))])
    guide+=inline+short
    guide.append('其他圖表 '+base+'match/index.txt')
    text='\n'.join(guide)+'\n'
    assert len(text.encode())<=24000
    (root/'index.txt').write_text(text)
    html='<details id="map-finder"><summary>按地區找統計地圖與原始資料</summary><p>'+TIP+'</p>'
    html+='<p><a href="'+GUIDE+'">精簡地圖目錄</a> · '+' · '.join(links)+'</p>'
    html+='<details><summary>地圖範圍與可用設定</summary><pre>'+escape('\n'.join(inline+short))+'</pre></details></details>'
    return html
