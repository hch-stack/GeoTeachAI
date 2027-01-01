"""One reviewed list for text readers, card details and search suggestions."""
from pathlib import Path
from teaching_guide import SITE, save

POLICY = ('先核對地區與尺度、界線版本、年份、指標、單位和分母。相符才給成圖和原始來源。'
          '找不到時先說缺什麼，再列可回答的問題、差異及來源。替代圖須明標「僅供參考」。'
          '不要用相近指標作答、換年份排名、把缺值當零或猜網址。無法核實就停止計算，請補原表或確認是否接受替代。')

# Each inner term group is OR. Groups across a row are AND.
def item(key,words,label,use,limit,path,ids='',svg=''):
    r=dict(id=key,match=[g.split('|') for g in words.split()],title=label,use=use,limit=limit,
           url=SITE+path,cards=ids.split())
    if svg:
        r.update(svg=SITE+svg+'.svg',bw=SITE+svg+'-bw.svg')
    return r


def rules():
    entries=[
      item('birth-rate','出生率|出生比率','粗出生率與出生登記',
           '可查各區全年出生登記人數。','要算粗出生率，須有同地區、同年度、同口徑的年中人口及定義。只找到年底人口就停止排名。','explore/towns.html',' '.join('TWA'+str(y) for y in range(2018,2026))),
      item('age','高齡|扶養比|老化|老年人口','人口年齡結構 2018–2025',
           '依縣市與年份查鄉鎮市區。','高齡占比用全體人口，扶養比用 15 至 64 歲人口當分母。戶籍人口不等於實住人口。','explore/towns.html','C49 C08 '+' '.join('AGE'+str(y) for y in range(2018,2026))),
      item('banana','香蕉','香蕉結實面積前五名｜2025',
           '比較有結果實的面積。','原表分列種植面積和結實面積。若問收穫面積，先確認定義，不能以兩者直接排名。','farm42/index.html#banana','FARM601C AG301','farm42/banana'),
      item('peanut','落花生|花生','雲林與彰化落花生收量｜2025',
           '比較全年作收量（公斤）。','限兩縣，總收量不能當作每公頃收量。','farm42/index.html#peanut','AG301','farm42/peanut'),
      item('pineapple','鳳梨|菠蘿','鳳梨收量｜2021–2025',
           '分縣市查五年變化。','使用縣市原表。鄉鎮加總可能有尾差，未列地區不補零。','farm42/index.html#pineapple','FARM602C AG301'),
      item('tea','茶葉|茶園','茶葉收量前五名｜2025',
           '查農糧署縣市收量和原表。','前五名圖無法代替全臺分布圖。','farm42/index.html#tea','FARM305C AG301','farm42/tea'),
      item('vietnam','越南 省|行政區|界線|底圖','越南省級界線｜改制後 34 單位',
           '查新版空白圖、圖資與改制對照。','舊版 63 單位不可直接配新版數值。跨年時先統一區界，比例須重算分母。','boundary42/index.html#vnm','REGVNM','boundary42/outline'),
      item('adm1','省界|州界|第一級行政區|一級行政區','各國第一級行政區圖資版本',
           '查可用版本與涵蓋範圍。','只有國家輪廓無法推知省界。版本不合時先查當地主管機關。','boundary42/index.html#world'),
      item('africa','非洲|撒哈拉 氣候|柯本|降水|雨量','非洲及周邊氣候分區｜1991–2020',
           '比較長期氣候帶。','合併為七組，不是逐年降水量或完整氣候細類。','nature42/index.html#africa','CL11 CL12 CL13 CL14 CL15','nature42/africa'),
      item('australia','澳洲|澳大利亞 雨量|降水|降雨|氣候','澳洲年平均降水量｜1991–2020',
           '比較內陸與沿海的多年平均。','不能指稱某年的實際雨量。','nature42/index.html#australia','CL27 CL28','nature42/australia'),
      item('australia2024','澳洲|澳大利亞 雨量|降水|降雨|氣候','澳洲全年降水量｜2024',
           '查看單年估計。','與多年平均圖的來源和解析度不同，不宜直接逐格相減。','nature42/index.html#australia2024','CL27 CL28','nature42/australia2024'),
      item('taiwan','臺灣|全臺|本島 一月|1月|01月|冬季 雨量|降水|降雨','臺灣本島及周邊降水量｜2024 年 1 月',
           '比較單月格網分布。','不代表歷年冬季或全部離島。格網估計不能替代測站紀錄。','nature42/index.html#taiwan','CL36 C60','nature42/taiwan'),
      item('nile','尼羅河','尼羅河主要河段與湖泊',
           '沿主要河段判讀位置。','選錄河段無法界定完整集水區，亦不能僅由線條繪製順序判定流向。','nature42/index.html#nile','','nature42/nile'),
      item('andes','安地斯|安第斯|祕魯海溝|秘魯海溝|納斯卡 剖面|隱沒|板塊','秘魯海溝與安地斯山地表剖面',
           '比較海底和地表高程。','無法推算地下板塊深度或隱沒角度。','core.html?id=NAT116&plot=line','NAT116'),
      item('plates','地震|板塊|火環','全球板塊與震央｜2020–2024',
           '比較板塊界線與規模 6 以上震央。','不能當成全體地震、地下剖面或災害風險。','stock41/index.html#plates','','stock41/plates'),
      item('contour','等高線|溪流流向','玉山周邊等高線',
           '以等高線觀察地表起伏。','辨讀 V 字須先確認山脊或谷地和高低方向。不能以概化河段強定實際流向。','outlines/svg/yushan.svg'),
      item('station','測站|氣候圖|氣溫年較差|月均溫','世界氣候圖｜2001–2025',
           '比較同一格網資料的季節差異。','NASA POWER 為格網平均，不代表整個國家或測站實測。降水為日均量，估計月量須乘當月平均天數。','stock41/index.html#climate',' '.join(f'CL{i:02}' for i in range(1,57))),
      item('tropic','北回歸線 臺灣|全臺|縣市','臺灣縣市界與北回歸線',
           '定位約北緯 23.44°。','含臺澎金馬，部分遠離島未顯示。','stock41/index.html#tw','','stock41/tropic'),
    ]
    from farm42 import PINE
    for row in entries:
        if row['id']=='pineapple':
            row['figures']=[dict(place=v[0],svg=SITE+'farm42/'+key+'.svg',bw=SITE+'farm42/'+key+'-bw.svg') for key,v in PINE.items()]
    return entries


def publish():
    entries=rules()
    save('shelf/alternatives.json',dict(policy=POLICY,items=entries))
    text=[POLICY,'逐項機讀 '+SITE+'shelf/alternatives.json']
    for r in entries:
        text.append(r['title']+'｜'+r['use']+r['limit']+' '+r['url'])
        for c in r.get('figures',[]):
            text.append(c['place']+' 彩色 '+c['svg']+' 黑白 '+c['bw'])
        if 'svg' in r:
            text.append('彩色 '+r['svg']+' 黑白 '+r['bw'])
    Path('shelf/alternatives.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    return entries
