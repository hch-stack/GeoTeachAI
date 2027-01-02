"""Small linked HTML editions derived from the same rows as the text atlas."""
from source_policy import SHORT
from collections import defaultdict
from html import escape
from pathlib import Path
from core_build import base, read
from quick_maps import link

ROOT = Path('digest')
START = base+'digest/'
LIMIT = 24000
GUIDE = '本站整理值須與原站查證分開說明。查不到原值勿推估，空白不補零。只給符合年份、範圍及指標的完整製圖連結。'
HELP = '跨年比較須核對同一行政區、單位與統計定義。比較比例請用百分點，計算成長率時須有非零基期。'
CSS = """body{margin:2em auto;padding:0 5%;max-width:60rem;line-height:1.65;color:#214638;overflow-wrap:anywhere;font-family:system-ui}
a{color:#11604a;text-underline-offset:3px}h1{font-size:1.4rem}h2{font-size:1.1rem}pre{white-space:pre-wrap;padding:1rem;background:#eff7f1;font: .95rem/1.8 monospace}
nav{font-size:.94rem}p{margin:.55rem 0}"""
def header(title):
    return ('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)}｜GeoTeachAI</title><link rel="stylesheet" href="style.css">'
            '<nav>'+link(base,'首頁')+' · '+link(START,'全庫索引')+' · '+link(base+'maps/','統計地圖')+'</nav>'
            '<main><h1>'+escape(title)+'</h1>')

def split_rows(lines,room):
    block=[]
    remaining=room
    for line in lines:
        n=len(line.encode())+1
        assert n<=room, (line[:30],n,room)
        if remaining<n:
            yield block
            block=[]
            remaining=room
        block.append(line)
        remaining-=n
    if block: yield block

def url(k):
    return START+k+'.html'

def shortcuts():
    groups = [('annual','臺灣出生、死亡、自然增減、遷入、遷出、淨遷移'),
              ('ages','臺灣年底年齡結構及扶養比'),('profiles','各國人口、經濟、土地與電力跨年折線圖'),
              ('regions','世界區域統計'),('world','世界銀行多年度指標與地圖'),('nature','高程剖面'),
              ('weather','世界測站降水與雨日'),('weatherplus','亞洲測站降水與雨日'),
              ('baseline','同站兩期氣溫比較'),('climate','各國測站月均溫'),('taiwan','臺灣鄉鎮人口密度、土地與產業')]
    return ' · '.join(link(url('group-'+k),name) for k,name in groups)

class Digest:
    def __init__(self,groups):
        ROOT.mkdir(exist_ok=True)
        (ROOT/'style.css').write_text(CSS)
        self.groups=groups
        self.directory=defaultdict(list)
        self.core={r[0]:r for r in read('core/search.json')}
        self.files=set()
        self.full=read('tables/cards.json')
    def save(self,k,body):
        assert k not in self.files and Path(k).name==k,k
        self.files.add(k)
        txt=body+'</main></html>'
        assert len(txt.encode())<=LIMIT,(k,len(txt.encode()))
        txt='\n'.join(s.rstrip() for s in txt.split('\n'))
        (ROOT/(k+'.html')).write_text(txt)
    def card(self,k,g,theme,title,head,cols,rows,charts,clean):
        sources=[s[3:] for s in head if s and s.startswith('來源 ')]
        assert sources,k
        top=header(title+' · '+k)
        top+='<p>'+link(url('group-'+g),self.groups[g])+' · '+link(self.full[k],'完整資料頁')+'</p>'
        top+='<p>來源 '+ ' · '.join(link(u) for u in sources)+'</p>'
        top+='<p>'+GUIDE+'</p>'
        if not rows:
            top+='<b>僅提供來源。本站沒有這份統計表或預設圖，請查原站。</b>'
            assert not charts,k
        if k=='C08':
            top+='<p>'+link(base+'maps/','單一縣市鄉鎮人口圖請按縣市選擇')+'</p>'
        import wdi49
        if k in wdi49.EXTRA:top+=link(base+"quick/"+k+".html","選擇瀏覽器 Python 圖表與年份")
        elif rows and not charts:top+='<b>可查數值，沒有預設圖。請勿推測網址。</b>'
        if g in ('ages','annual','profiles','regions','world','taiwan'):
            top+='<p>'+HELP+'</p>'
        if g in ('ages','annual'):
            top+='<p>查其他年份 '+ ' · '.join(link(url(t),t[-4:]) for t,r in self.core.items() if r[2]==g)+'</p>'
        for s in head:
            if s and s.startswith('同站另一期 '):
                top+='<p>'+link(url(s.split('/')[-1][:-4]),'同站另一期氣溫')+'</p>'
        notes=[s for s in head if s and not s.startswith(('來源 ','Python ','本站 http','完整資料 ','同站另一期 ','所有製圖網址 ')) and '\n'+base+'stats.html?' not in s]
        notes=[s for s in notes if base+'map-finder/' not in s]
        bottom='<h2>定義、授權與限制</h2>'+''.join('<p>'+escape(s)+'</p>' for s in notes)
        routes=['<p>'+escape(name)+'<br>\n'+link(u)+'\n</p>' for name,u in charts]
        extra=[]
        if len((''.join(routes)+top+bottom).encode())>13500:
            extra=list(split_rows(routes,19000))
            routes=[]
            for i,chunk in enumerate(extra,1):
                key=k+'-plots-'+str(i)
                self.save(key,header(title+'｜製圖 '+str(i))+link(url(k),'回數值與來源')+'<p>'+GUIDE+'</p>'+''.join(chunk))
                routes.append(link(url(key),'製圖 '+str(i)+' · '+chunk[0].split('<br>')[0][3:32]+' … '+chunk[-1].split('<br>')[0][3:32]))
        top+='\n'.join(routes)
        fields=escape('\t'.join(map(clean,cols)))
        room=LIMIT-len((top+bottom+fields).encode())-1550
        parts=list(split_rows((escape('\t'.join(map(clean,row))) for row in rows),room)) or [[]]
        for i,part in enumerate(parts):
            nav=''
            if len(parts)>1:
                nav=f'<p>第 {i+1}/{len(parts)} 頁。未讀完所有頁面不可作整體排名。 '
                def part_label(j):
                    block=parts[j]
                    col=1 if g=='world' else 0
                    a,b=(s.split('\t')[col][:12] for s in (block[0],block[-1]))
                    return str(j+1)+'（'+a+' … '+b+'）'
                nav+=' · '.join(link(url(k+('-p'+str(j+1) if j else '')),part_label(j)) for j in range(len(parts)))+'</p>'
            table='<h2>本站整理值</h2><pre>'+fields+'\n'+'\n'.join(part)+'</pre>' if rows else ''
            self.save(k+('-p'+str(i+1) if i else ''),top+nav+table+bottom)
        label='圖表與數值' if charts else ('資料表' if rows else '僅來源')
        self.directory[g].append((theme,title,k,label))
    def finish(self):
        menu=header('地理資料、來源與 Python 製圖')+'<p>'+GUIDE+HELP+'</p>'
        menu+='<p>'+SHORT+'</p>'+route_help()+'<p>'+shortcuts()+'</p>'
        for g,items in self.directory.items():
            title=self.groups[g]
            key='group-'+g
            menu+='<p>'+link(url(key),title+f'（{len(items)}）')+'</p>'
            entries=sorted(items)
            lines=['<p>'+escape(theme)+' '+link(url(k),name)+' · '+label+'</p>' for theme,name,k,label in entries]
            parts=list(split_rows(lines,20800))
            listing=header(title)+'<p>'+GUIDE+'</p>'
            if len(parts)==1:
                listing+=''.join(lines)
            else:
                offset=0
                for j,part in enumerate(parts):
                    sub=key+'-'+str(j+1)
                    def label(idx):
                        t,n,_,_=entries[idx]
                        return t+' '+n.split('｜')[0][:18]
                    span=label(offset)+' ～ '+label(offset+len(part)-1)
                    listing+='<p>'+link(url(sub),span)+'</p>'
                    self.save(sub,header(title+' · '+span)+link(url(key),'其他分頁')+''.join(part))
                    offset+=len(part)
            self.save(key,listing)
        self.save('index',menu)
        add_bridges()


def home():
    text = '<details class="fastmaps"><summary>跨年比較、測站與地形剖面</summary><p>'+shortcuts()+'</p>'
    text += '<p>各年鄉鎮出生、死亡、自然增減、戶籍遷移 '+ ' · '.join(
        link(url(k),k[3:]) for k,_,g,*_ in read('core/search.json') if g=='annual')+'</p>'
    from text_atlas import ALIASES
    text += '<p>跨國及跨年地圖 '+ ' · '.join(link(url(k),title) for k,title in ALIASES.items())+'</p>'
    return text+'<p>'+HELP+'</p></details>'

def city_counts():
    links=[]
    for r in read('api/stat-all.json').values():
        if r['id']=='C08' and r['area'] not in ('county','town') and r['metric']=='age65' and r['kind']=='symbol':
            links.append(link(r['url'],r['area']))
    assert len(links)==22
    return '<p><b>2025 年底各區 65 歲以上人數分級符號圖</b>（人數用圓形，高齡占比才用分層設色）<br>'+' · '.join(links)+'</p>'


def route_help():
    return ('<p>'+link(url('lines'),'單一國家跨年折線圖｜都市人口占比、人口、森林、經濟')+
            ' · '+link(url('relief'),'158 條地形高程剖面｜依地名、南北或東西方向找圖')+'</p>')


def add_bridges():
    # Short indexes preserve direction and distinguish timeline links from single-year maps.
    profiles=[c for b in read('core/index.json')['batches'] if b['group']=='profiles'
              for c in read(b['url'].removeprefix(base))]
    indicators={f for c in profiles for f in c['charts']}
    lines=header('各國歷年折線圖｜2010–2024')+'<p>按經濟體讀各年數值與折線圖。全球單年分布圖不能代替歷年趨勢。缺值不補零。</p>'
    lines+=' · '.join(link(url(c['id']),c['title'].split('｜')[0]) for c in profiles)
    relief=header('高程剖面｜依沿線地名及方向選圖')+'<p>以沿線取樣高程為準，不代表山峰高度。切勿用其他方向的剖面替代。</p>'
    for k,_,g,t,name,*_ in read('core/search.json'):
        if g=='nature':
            relief+=link(url(k),name.removesuffix('高程剖面'))+' · '
        if g=='world' and k.removeprefix('WB-') in indicators:
            for f in ROOT.glob(k+'*.html'):
                if f.stem!=k and not f.stem.startswith(k+'-p'):continue
                text=f.read_text()
                prompt='<p>'+link(url('lines'),'要看單一國家歷年折線圖，請在這裡選國家')+'。下列年份製圖只顯示全球單年分布。</p>'
                if prompt not in text:
                    text=text.replace('</h1>','</h1>'+prompt,1)
                    assert len(text.encode())<=LIMIT
                    f.write_text(text)
    for k,body in [('lines',lines),('relief',relief)]:
        text=body+'</main></html>'
        assert len(text.encode())<=LIMIT,(k,len(text.encode()))
        (ROOT/(k+'.html')).write_text(text)
