"""Conservative Chinese question matching, shared by the browser and Python packages."""
import re,unicodedata

SCOPES={'臺灣鄉鎮市區':'town','臺灣縣市':'county','全球':'world'}
PLACE={'臺灣鄉鎮市區':'臺灣各鄉鎮市區 臺灣各鄉鎮 臺灣鄉鎮 全臺各鄉鎮市區 全臺各鄉鎮 全臺鄉鎮 臺灣各區鄉鎮 臺灣的各鄉鎮 臺灣各鄉鎮區',
       '臺灣縣市':'全臺各縣市 臺灣各縣市 臺灣各縣市的',
       '全球':'全球各國 全世界各國 世界各國 各國 世界各地 全世界'}
ALIASES={
 '年底戶籍人口數':'人口數 戶籍人口數 戶籍人口 總人口 人口總數 年底人口 人口',
 '年底戶籍65歲以上人口占比':'高齡人口比例 高齡人口占比 老年人口比例 老年人口占比 65歲以上人口比例 65歲以上人口占比 年底高齡人口比例',
 '年底戶籍65歲以上人口數':'高齡人口數 老年人口數 65歲以上人口數',
 '年底戶籍0–14歲人口占比':'幼年人口占比 幼年人口比例',
 '年底戶籍15–64歲人口占比':'工作年齡人口占比 工作年齡人口比例',
 '年底戶籍扶養比':'扶養比',
 '65歲以上人口占比':'高齡人口比例 高齡人口占比 老年人口占比 65歲以上人口比例',
 '總人口':'人口總數 人口數 人口',
 '都市人口占比':'都市化率 都市人口比例',
 '網際網路使用人口占比':'網路使用率 上網人口比例 網路使用人口占比 上網率',
 '國內生產毛額':'GDP(當期美元) 當期美元GDP 名目GDP(美元)',
 '平均每人國內生產毛額':'人均GDP(當期美元) 人均國內生產毛額',
 '森林占土地面積':'森林覆蓋率 森林面積占比',
 '人均境內可再生淡水資源量':'人均可再生淡水資源量 每人境內可再生淡水資源量',
 '農林漁業附加價值占GDP比率':'農林漁業占GDP比率',
 '工業附加價值占GDP比率':'工業占GDP比率',
 '服務業附加價值占GDP比率':'服務業占GDP比率',
 '綜所稅申報每戶平均總所得':'每申報戶平均總所得',
 '刑案發生率(按機關別)':'刑案發生率'}
LAYERS={'rivers':'河川 河流 主要河川 主要河段 河道','cities':'主要城市 城市','places':'城鎮 主要城鎮',
        'rail':'臺鐵車站 臺鐵站','latitude':'緯線 參考緯線','weather':'氣象站 氣象測站 氣象署測站','streams':'補充河段'}
def norm(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s).replace('台','臺')).upper()

def ask(message):
    return dict(action='clarify',ask=message)

def local_population(text):
    """Only route a single supported county and a single unambiguous indicator."""
    from urllib.parse import quote
    counties = ('基隆市 臺北市 新北市 桃園市 新竹市 新竹縣 苗栗縣 臺中市 彰化縣 南投縣 '
                '雲林縣 嘉義市 嘉義縣 臺南市 高雄市 屏東縣 宜蘭縣 花蓮縣 臺東縣 澎湖縣 金門縣 連江縣')
    match = re.fullmatch(
        r'(?:請)?(?:幫我)?(?:畫出|畫|繪製)?(?:2025年(?:底|12月(?:底)?)?)?'
        r'('+'|'.join(counties.split())+r')(?:2025年(?:底|12月(?:底)?)?)?'
        r'(?:各鄉鎮市區|各鄉鎮市|各鄉鎮|各區)?(?:的)?(?:戶籍)?'
        r'(總人口數?|(?:高齡|老年|65歲以上)人口(?:數|人數|占比|佔比|比例))'
        r'(?:分布|分佈)?(?:地圖|圖)?[。？?]?',text)
    if not match or text.count('2025') != 1:
        return None
    county, metric = match.groups()
    if ('各區' in text and county.endswith('縣')) or ('各鄉鎮' in text and county.endswith('市')):
        return None
    if metric.startswith('總'):
        code = 'total-symbol'
    elif metric.endswith('數'):
        code = 'age65-symbol'
    else:
        code = 'rate-shade'
    root = 'https://hch-stack.github.io/GeoTeachAI/'
    return dict(action='browser',verified=False,county=county,
                map=root+'stats.html?map=C08-2025-'+code+'-'+quote(county),
                data=root+'maps/C08-'+quote(county)+'.html',
                note='2025 年底縣市內各鄉鎮市區。請開啟製圖網址，未核對原表前僅能稱本站整理值。')


def resolve(question,finder):
    if len(question)>350:return ask('請縮短需求，指定一個範圍和一至兩項指標。')
    s=norm(question)
    local=local_population(s)
    if local:return local
    if re.search('近幾年|最近|去年|前年|最新|今年|歷年|每年|逐年|趨勢|每一年',s):
        return ask('請指定一個西元年份，或要比較的兩個年份。差額圖只比較兩個時間點。')
    years=re.findall(r'(?<!\d)(?:19|20)\d\d(?!\d)',s)
    if not 1<=len(years)<=2 or len(set(years))!=len(years):return ask('請提供一個或兩個不同的西元年份。')
    s=re.sub(r'(?:19|20)\d\d(?:年(?!底))?','',s)
    s=s.replace('年底臺灣','臺灣').replace('年底全臺','全臺') if '鄉鎮' in s and '人口' in s else s
    areas={x:k for k,v in PLACE.items() for x in [k]+v.split()}
    found=[]
    def area(m):
        found.append(areas[m[0]])
        return ' '
    s=re.sub('|'.join(sorted(areas,key=len,reverse=True)),area,s)
    if len(found)!=1:return ask('要比較全球各國、臺灣各縣市，還是臺灣各鄉鎮市區？請指定單一尺度。')
    prefix=found[0]
    scope=SCOPES[prefix]
    terms={};options={}
    for row in finder['series']:
        label=row['label']
        if not label.startswith(prefix):continue
        name=norm(label[len(prefix):])
        options.setdefault(label,set()).update(row['years'])
        variants=[name]+ALIASES.get(name,'').split()
        if '全年收量' in name:variants+=[name.replace('全年收量',v) for v in ['產量','全年產量','收量']]
        if '全年種植面積' in name:variants.append(name.replace('全年',''))
        for v in variants:
            if v in terms and terms[v]!=label:raise ValueError('指標別名重複')
            terms[v]=label
    indicators=[]
    def metric(m):
        indicators.append(terms[m[0]])
        return ' '
    s=re.sub('|'.join(map(re.escape,sorted(terms,key=len,reverse=True))),metric,s)
    if '老化' in s and not any('65' in x and '占比' in x for x in indicators):
        return ask('想用高齡人口占比的百分點變化，還是老化指數？兩者分母不同。')
    if not 1<=len(indicators)<=2 or len(set(indicators))!=len(indicators):
        return ask('請指定一至兩個不同指標。作物請明列品種及收量或種植面積。')
    if len(indicators)==2 and len(years)==2:return ask('請選單一指標跨年，或同年兩項指標。')
    if len(years)==1 and re.search('變化|增加|減少|差額|老化最快|成長',s):return ask('請提供變化的起訖年份。')
    if '是否有關' in s or '相關性' in s:
        if len(indicators)!=2:return ask('請明列同一年兩個要比較的指標。')
        if any(next(row['unit'] for row in finder['series'] if row['label']==x) not in ('%','當期美元／人') for x in indicators):return ask('總量受地區規模影響，請先選擇可比較的比率指標。')
        s=s.replace('是否有關','').replace('相關性','')
    no=bool(re.search('不加圖層|不疊圖|不要圖層|只畫統計圖',s))
    layers=[]
    for key,names in LAYERS.items():
        for n in sorted(names.split(),key=len,reverse=True):
            if n in s:
                s=s.replace(n,' ')
                if key not in layers:layers.append(key)
    allowed={'rivers','latitude','cities'} if scope=='world' else {'rivers','latitude','rail','places','weather','streams'}
    if not set(layers)<=allowed or len(layers)>2 or (no and layers):
        return ask('請選至多兩個符合底圖的圖層。世界可選河川、城市或緯線，臺灣另有城鎮、臺鐵車站與氣象站。')
    # Match complete phrases only. Unknown qualifiers (e.g. a city, a rate or a negation) stop plotting.
    words='不加圖層 不疊圖 不要圖層 只畫統計圖 哪裡老化最快 哪些地方老化最快 老化最快 哪裡增加最多 哪裡最高 哪裡最低 哪些地區 最高 最低 增加最多 變化 差額 百分點 兩年之間 比較 探討 對照 分布 分佈 空間 地圖 製圖 畫出 畫一張 繪製 繪圖 畫 做一張 地理課 高中 國中 國小 學生 老師 課堂 使用 請 幫我 想看 做成 分別 呈現 繪出 幫忙 哪些地方 一起 兩張 並列 畫成 想知道 我想 我要 想 用 以 從 顯示 加上 疊加 疊上 套疊 加 配上 搭配 和 與 及 以及 並 再 看 的 在 把 到 至 一張 附上資料來源 附上來源 提供來源 黑白 彩色 印刷 版'.split()
    s=re.sub('|'.join(sorted(words,key=len,reverse=True)),'',s)
    if re.sub(r'[\s、,。.!?~:;–—\-]','',s):return ask('部分條件無法核對，請確認範圍、指標或圖層。不會自動改用其他資料。')
    pairs=[(y,x) for y in sorted(years,reverse=True) for x in indicators]
    for y,x in pairs:
        if y not in options[x]:return ask(x+'沒有指定年份。可選 '+ '、'.join(sorted(options[x]))+' 年。')
    labels=[y+'年'+x for y,x in pairs]
    if not layers and not no:
        key=indicators[0]
        human=bool(re.search('人口|生產毛額|刑案|戶籍|所得|工業|服務業',key))
        hydro=bool(re.search('水|森林|耕|農|面積|收量|產量',key))
        layers=['rivers' if hydro else ('cities' if scope=='world' else 'places') if human else 'latitude']
    return dict(action='resolved',labels=labels,layers=layers,scope=scope)

def rank_association(pairs):
    """Spearman's descriptive statistic over common areas, averaging tied ranks."""
    from decimal import Decimal
    import math
    def ranks(index):
        values=[Decimal(str(row[index])) for row in pairs]
        ordered=sorted(range(len(values)),key=values.__getitem__)
        scores=[0]*len(values)
        i=0
        while i<len(values):
            j=i+1
            while j<len(values) and values[ordered[i]]==values[ordered[j]]:j+=1
            for k in ordered[i:j]:scores[k]=(i+j-len(values))/2
            i=j
        return scores
    if len(pairs)<3:return None
    x,y=ranks(1),ranks(2)
    denominator=math.sqrt(sum(v*v for v in x)*sum(v*v for v in y))
    return round(sum(a*b for a,b in zip(x,y))/denominator,4) if denominator else None
