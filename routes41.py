"""Build script-free direct links from catalogue metadata. Never infer a missing metric."""
from collections import defaultdict
from pathlib import Path
from teaching_guide import SITE,load

ROOT=SITE+'shelf/'
LABELS={'age65':'65歲以上人數','senior_pct':'高齡占比','population':'年底人口',
        'dependency_ratio':'扶養比','age0_14':'幼年人口','age15_64':'15–64歲人口',
        'births':'出生登記人數','deaths':'死亡登記人數','natural_change':'自然增減',
        'move_in':'遷入','move_out':'遷出','net_moves':'淨遷移'}
WORLD={'EN.POP.DNST':'人口密度（每平方公里陸地人口）','NY.GDP.PCAP.CD':'人均 GDP（當年美元）',
       'SP.POP.TOTL':'總人口','SP.POP.65UP.TO.ZS':'高齡人口比例','SP.URB.TOTL.IN.ZS':'都市人口比例',
       'SP.DYN.TFRT.IN':'總生育率','NY.GDP.MKTP.CD':'GDP（當年美元）','SP.DYN.LE00.IN':'出生時平均餘命',
       'AG.LND.FRST.ZS':'森林面積比例','AG.LND.ARBL.ZS':'可耕地比例','SP.POP.GROW':'人口成長率',
       'SP.POP.0014.TO.ZS':'幼年人口比例','SP.RUR.TOTL.ZS':'鄉村人口比例'}

def write(path,lines):
    file=Path('shelf/'+path+'.txt')
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_text('\n'.join(lines)+'\n',encoding='utf-8')

def publish(cards,outlines,stock):
    top=['GeoTeachAI 直接製圖。選相符的連結，完整保留 ? 與 & 後的參數。製圖網址請勿改成搜尋語句。']
    top.extend(['農業、城市氣候、世界統計按主題讀取 '+SITE+'quick/index.json',
                '地形、降水與板塊樣線及練習圖 '+SITE+'nature46/index.html',
                '缺資料先說明差異，替代圖不可冒充原題。依主題找圖與查證 '+ROOT+'alternatives.txt',
                '非洲氣候、澳洲與臺灣降雨、尼羅河 '+SITE+'nature42/index.html',
                '各國第一級行政區版本、越南改制後 34 單位 '+SITE+'boundary42/index.html',
                '鳳梨歷年收量、落花生、香蕉結實面積、茶葉 '+SITE+'farm42/index.html'])
    years=sorted(int(k[3:]) for k in cards if k.startswith('AGE') and k[3:].isdigit() and cards[k].get('group')=='ages')
    top+=['臺灣單一縣市各區 2018–2025。先查當年縣市表，直接給含 county 的網址。出生死亡是登記數，不是率。高齡占比以年底人口為分母。']
    for group in ('AGE','TWA'):
        card=cards[group+str(years[-1])]
        top.append('、'.join(LABELS[k]+'='+k for k in card['charts']))
        top.append('範例（更換卡號中的年份、指標、縣市） '+next(iter(card['charts'].values()))+'&county=新竹縣')
    top.extend(f'{y} 人口 {ROOT}local/AGE{y}.txt 出生、死亡與遷移 {ROOT}local/TWA{y}.txt' for y in reversed(years))
    top.extend(['各國空白圖與臺灣鄉鎮無字底圖 '+ROOT+'blank.txt','氣候圖 '+ROOT+'climate.txt','臺灣作物 '+ROOT+'crops.txt','臺灣與世界人口 '+ROOT+'people.txt',
                '作物縣市原表（含落花生、茶葉）請查 recommend.references '+ROOT+'item/AG301.json',
                '臺灣縣市界與北回歸線（有範圍限制） '+SITE+'stock41/tropic.svg',
                '板塊與震央（有年代與規模限制） '+SITE+'stock41/plates.svg','圖源與選錄範圍 '+SITE+'stock41/plates.json',
                '各國指標（選讀年份與缺值，經濟體不等同主權國家）'])
    world=[]
    for code,label in WORLD.items():
        k='WB-'+code
        row=cards.get(k)
        if not row or not row.get('charts'):
            continue
        year=max(row['charts'])
        top.append(f"{label} {year} {row['charts'][year]}")
        world.extend([label+' '+row['unit'],ROOT+'item/'+k+'.json',row['source']])
    top.extend(['世界指標來源 '+ROOT+'world.txt','各國與地區歷年趨勢 '+ROOT+'countries.txt','更多資料與限制 '+ROOT+'start.txt'])
    write('routes',top)
    write('world',world)
    profile=['按國家選卡，依 settings.plots 取得每項指標的折線圖，核對單位。']
    for c in cards.values():
        if c.get('group')=='profiles':
            profile.append(c['name']+' '+ROOT+'item/'+c['id']+'.json')
    write('countries',profile)
    blank=['無字底圖。原 SVG 可能有標題與經緯線，要無字請用下列網址。國界概化，不含各國國內省界。']
    for group in ('country','county','town','taiwan','region'):
        rows=sorted((v['title'],v['page']) for v in outlines.values() if v['kind']==group)
        for start in range(0,len(rows),30):
            chunk=rows[start:start+30]
            page='local/'+group+'-'+str(start//30+1)
            write(page,[name+' '+url+'&title=0&grid=0' for name,url in chunk])
            blank.append('、'.join(t for t,_ in chunk)+' '+ROOT+page+'.txt')
    blank[1:1]=['越南省級界線 2025 改制後 34 單位（另附圖，舊統計不可直接套用） '+SITE+'boundary42/outline.svg 黑白 '+SITE+'boundary42/outline-bw.svg 對照與來源 '+SITE+'boundary42/index.html#vnm','臺灣縣市界與北回歸線（約 23.44°N）含臺澎金馬，圖框外遠離島未顯示。彩色 '+SITE+'stock41/tropic.svg 黑白 '+SITE+'stock41/tropic-bw.svg 圖資 '+SITE+'gis/county.geojson']
    write('blank',blank)
    categories=defaultdict(list)
    for r in stock:
        category='climate' if r['id'].startswith('CL') else 'crops' if r['id'].startswith('FARM') else 'people'
        categories[category].append(r['title']+' '+r['svg'])
    categories['climate'].insert(0,'區域氣候分區與降水格網（非洲、澳洲、臺灣） '+SITE+'nature42/index.html')
    categories['crops'].insert(0,'縣市鳳梨歷年圖、落花生、香蕉結實面積、茶葉 '+SITE+'farm42/index.html 數值與圖檔 '+SITE+'farm42/index.json')
    for group,lines in categories.items():
        write(group,['現成彩色圖。黑白版、原始資料與查證限制 '+SITE+'stock41/index.html',*lines])
