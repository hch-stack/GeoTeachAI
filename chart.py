"""Python runs locally inside Pyodide. No code is accepted from query strings."""
import json,math,html,csv,io,statistics,hashlib,zipfile,base64
# Taiwanese display labels for Natural Earth features and statistical economies.
# Keep the raw geometry, WDI join keys and unmatched codes (including XKX vs _KOS) separate.
WORLD_TW={
 "ABW": "荷屬阿魯巴",
 "AFG": "阿富汗",
 "AGO": "安哥拉",
 "AIA": "安圭拉",
 "ALA": "奧蘭群島",
 "ALB": "阿爾巴尼亞",
 "AND": "安道爾",
 "ARE": "阿拉伯聯合大公國",
 "ARG": "阿根廷",
 "ARM": "亞美尼亞",
 "ASM": "美屬薩摩亞",
 "ATA": "南極洲",
 "ATF": "法屬南方及南極領地",
 "ATG": "安地卡及巴布達",
 "AUS": "澳洲",
 "AUT": "奧地利",
 "AZE": "亞塞拜然",
 "BDI": "蒲隆地",
 "BEL": "比利時",
 "BEN": "貝南",
 "BFA": "布吉納法索",
 "BGD": "孟加拉",
 "BGR": "保加利亞",
 "BHR": "巴林",
 "BHS": "巴哈馬",
 "BIH": "波士尼亞與赫塞哥維納",
 "BLM": "聖巴瑟米島",
 "BLR": "白俄羅斯",
 "BLZ": "貝里斯",
 "BMU": "百慕達",
 "BOL": "玻利維亞",
 "BRA": "巴西",
 "BRB": "巴貝多",
 "BRN": "汶萊",
 "BTN": "不丹",
 "BWA": "波札那",
 "CAF": "中非共和國",
 "CAN": "加拿大",
 "CHE": "瑞士",
 "CHI": "海峽群島",
 "CHL": "智利",
 "CHN": "中國",
 "CIV": "象牙海岸",
 "CMR": "喀麥隆",
 "COD": "剛果（金夏沙）",
 "COG": "剛果（布拉薩）",
 "COK": "庫克群島",
 "COL": "哥倫比亞",
 "COM": "葛摩",
 "CPV": "維德角",
 "CRI": "哥斯大黎加",
 "CUB": "古巴",
 "CUW": "庫拉索",
 "CYM": "開曼群島",
 "CYP": "賽普勒斯",
 "CZE": "捷克",
 "DEU": "德國",
 "DJI": "吉布地",
 "DMA": "多米尼克",
 "DNK": "丹麥",
 "DOM": "多明尼加共和國",
 "DZA": "阿爾及利亞",
 "ECU": "厄瓜多",
 "EGY": "埃及",
 "ERI": "厄利垂亞",
 "ESH": "西撒哈拉",
 "ESP": "西班牙",
 "EST": "愛沙尼亞",
 "ETH": "衣索比亞",
 "FIN": "芬蘭",
 "FJI": "斐濟",
 "FLK": "福克蘭群島",
 "FRA": "法國",
 "FRO": "法羅群島",
 "FSM": "密克羅尼西亞",
 "GAB": "加彭",
 "GBR": "英國",
 "GEO": "喬治亞",
 "GGY": "根西島",
 "GHA": "迦納",
 "GIB": "直布羅陀",
 "GIN": "幾內亞",
 "GMB": "甘比亞",
 "GNB": "幾內亞比索",
 "GNQ": "赤道幾內亞",
 "GRC": "希臘",
 "GRD": "格瑞那達",
 "GRL": "格陵蘭",
 "GTM": "瓜地馬拉",
 "GUM": "關島",
 "GUY": "蓋亞那",
 "HKG": "香港",
 "HMD": "赫德島與麥唐納群島",
 "HND": "宏都拉斯",
 "HRV": "克羅埃西亞",
 "HTI": "海地",
 "HUN": "匈牙利",
 "IDN": "印尼",
 "IMN": "曼島",
 "IND": "印度",
 "IOT": "英屬印度洋領地",
 "IRL": "愛爾蘭",
 "IRN": "伊朗",
 "IRQ": "伊拉克",
 "ISL": "冰島",
 "ISR": "以色列",
 "ITA": "義大利",
 "JAM": "牙買加",
 "JEY": "澤西島",
 "JOR": "約旦",
 "JPN": "日本",
 "KAZ": "哈薩克",
 "KEN": "肯亞",
 "KGZ": "吉爾吉斯",
 "KHM": "柬埔寨",
 "KIR": "吉里巴斯",
 "KNA": "聖克里斯多福及尼維斯",
 "KOR": "韓國",
 "KWT": "科威特",
 "LAO": "寮國",
 "LBN": "黎巴嫩",
 "LBR": "賴比瑞亞",
 "LBY": "利比亞",
 "LCA": "聖露西亞",
 "LIE": "列支敦斯登",
 "LKA": "斯里蘭卡",
 "LSO": "賴索托",
 "LTU": "立陶宛",
 "LUX": "盧森堡",
 "LVA": "拉脫維亞",
 "MAC": "澳門",
 "MAF": "法屬聖馬丁",
 "MAR": "摩洛哥",
 "MCO": "摩納哥",
 "MDA": "摩爾多瓦",
 "MDG": "馬達加斯加",
 "MDV": "馬爾地夫",
 "MEX": "墨西哥",
 "MHL": "馬紹爾群島",
 "MKD": "北馬其頓",
 "MLI": "馬利",
 "MLT": "馬爾他",
 "MMR": "緬甸",
 "MNE": "蒙特內哥羅",
 "MNG": "蒙古",
 "MNP": "北馬利安納群島",
 "MOZ": "莫三比克",
 "MRT": "茅利塔尼亞",
 "MSR": "蒙哲臘",
 "MUS": "模里西斯",
 "MWI": "馬拉威",
 "MYS": "馬來西亞",
 "NAM": "納米比亞",
 "NCL": "新喀里多尼亞",
 "NER": "尼日",
 "NFK": "諾福克島",
 "NGA": "奈及利亞",
 "NIC": "尼加拉瓜",
 "NIU": "紐埃",
 "NLD": "荷蘭",
 "NOR": "挪威",
 "NPL": "尼泊爾",
 "NRU": "諾魯",
 "NZL": "紐西蘭",
 "OMN": "阿曼",
 "PAK": "巴基斯坦",
 "PAN": "巴拿馬",
 "PCN": "皮特肯群島",
 "PER": "秘魯",
 "PHL": "菲律賓",
 "PLW": "帛琉",
 "PNG": "巴布亞紐幾內亞",
 "POL": "波蘭",
 "PRI": "波多黎各",
 "PRK": "北韓",
 "PRT": "葡萄牙",
 "PRY": "巴拉圭",
 "PSE": "巴勒斯坦自治區",
 "PYF": "法屬玻里尼西亞",
 "QAT": "卡達",
 "ROU": "羅馬尼亞",
 "RUS": "俄羅斯",
 "RWA": "盧安達",
 "SAU": "沙烏地阿拉伯",
 "SDN": "蘇丹",
 "SEN": "塞內加爾",
 "SGP": "新加坡",
 "SGS": "南喬治亞及南三明治群島",
 "SHN": "聖赫勒拿島",
 "SLB": "索羅門群島",
 "SLE": "獅子山",
 "SLV": "薩爾瓦多",
 "SMR": "聖馬利諾",
 "SOM": "索馬利亞",
 "SPM": "聖皮埃與密克隆群島",
 "SRB": "塞爾維亞",
 "SSD": "南蘇丹",
 "STP": "聖多美普林西比",
 "SUR": "蘇利南",
 "SVK": "斯洛伐克",
 "SVN": "斯洛維尼亞",
 "SWE": "瑞典",
 "SWZ": "史瓦帝尼",
 "SXM": "荷屬聖馬丁",
 "SYC": "塞席爾",
 "SYR": "敘利亞",
 "TCA": "土克斯及開科斯群島",
 "TCD": "查德",
 "TGO": "多哥",
 "THA": "泰國",
 "TJK": "塔吉克",
 "TKM": "土庫曼",
 "TLS": "東帝汶",
 "TON": "東加",
 "TTO": "千里達及托巴哥",
 "TUN": "突尼西亞",
 "TUR": "土耳其",
 "TUV": "吐瓦魯",
 "TWN": "臺灣",
 "TZA": "坦尚尼亞",
 "UGA": "烏干達",
 "UKR": "烏克蘭",
 "URY": "烏拉圭",
 "USA": "美國",
 "UZB": "烏茲別克",
 "VAT": "梵蒂岡",
 "VCT": "聖文森及格瑞那丁",
 "VEN": "委內瑞拉",
 "VGB": "英屬維京群島",
 "VIR": "美屬維京群島",
 "VNM": "越南",
 "VUT": "萬那杜",
 "WLF": "瓦利斯與富圖納群島",
 "WSM": "薩摩亞",
 "XKX": "科索沃",
 "YEM": "葉門",
 "ZAF": "南非",
 "ZMB": "尚比亞",
 "ZWE": "辛巴威",
 "_ATC": "亞士摩及卡地爾群島",
 "_CYN": "北賽普勒斯",
 "_IOA": "澳屬印度洋領地",
 "_KAS": "錫亞琴冰河",
 "_KOS": "科索沃",
 "_SOL": "索馬利蘭"
}
def text(x,y,v,size=17,anchor='start',fill='#153c42',part=''):
 return f'<text data-part="{part}" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}">{html.escape(str(v))}</text>'
def svg(body,h):
 return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {h}" width="1000" height="{h}" font-family="sans-serif"><rect width="100%" height="100%" fill="white"/>{body}</svg>'
def num(x):
 x=float(x)
 if not math.isfinite(x) or abs(x)>1e14:raise ValueError()
 return x
def fmt(v):
 return f'{v:,.2f}'.rstrip('0').rstrip('.') if abs(v)>=.01 else f'{v:.4g}'
def xlsx_xml(raw):
 with zipfile.ZipFile(io.BytesIO(base64.b64decode(raw))) as z:
  if len(z.infolist())>250 or sum(x.file_size for x in z.infolist())>8_000_000:raise ValueError()
  paths=['xl/sharedStrings.xml','xl/workbook.xml','xl/_rels/workbook.xml.rels']
  data={k:z.read(k).decode('utf-8-sig') for k in z.namelist() if k in paths or k.startswith('xl/worksheets/sheet') and k.endswith('.xml')}
  if any('<!DOCTYPE' in s or '<!ENTITY' in s for s in data.values()):raise ValueError()
  return json.dumps(data)
def population(k,rows,opts):
 out={}
 for row in rows:
  name,y,t,*rest=row
  if y!=opts['year']:continue
  a=int(rest[-1]);t=int(t)
  if k=='C08':
   if opts['scale']=='county':name=name[:3]
   elif opts.get('county') and not name.startswith(opts['county']):continue
  t0,a0=out.get(name,(0,0))
  assert 0<a<t
  out[name]=(t+t0,a+a0)
 assert out
 return out
def cartography(shapes,values,method,symbol=False,world=False,unit='%',insets=False):
 assert values and method in ('fixed','quantile','signed')
 if not world:assert set(values)<={n for _,n,*_ in shapes}
 nums=sorted(values[c if world else n] for c,n,*_ in shapes if (c if world else n) in values)
 assert nums
 cuts=[10,15,20,25] if method=='fixed' else sorted(set(nums[len(nums)*i//5] for i in range(1,5))-{nums[0]})
 colors=['#e2f4ee','#9edccd','#53baae','#1c8387','#084b5e']
 if method=='signed':
  assert not world and not symbol and all(float(v).is_integer() for v in nums)
  cuts=[-99,0,1,100]
  colors=['#914609','#edb461','#f7f5ed','#78c7cd','#14537b']
 trimmed=False
 if not world:
  # Omit remote outlying polygons only, preserving at least one polygon per unit.
  visible=[]
  for c,n,p,rings in shapes:
   local=[r for r in rings if all(-50000<=x<=370000 and -2930000<=y<=-2400000 for x,y in r)]
   assert local
   trimmed|=len(local)!=len(rings)
   visible.append((c,n,p,local))
  shapes=visible
 # Keep the classification and original geography intact. Only the final drawing
 # transform differs by island group, and only for unlayered nationwide shading.
 islands=('連江縣','金門縣','澎湖縣')
 insets=insets and not symbol and not world and len({s[1][:3] for s in shapes})==22
 frames={}
 if insets:
  for i,county in enumerate(islands):
   ix,iy=zip(*(p for s in shapes if s[1].startswith(county) for ring in s[3] for p in ring))
   factor=min(200/(max(ix)-min(ix)),111/(max(iy)-min(iy)))
   frames[county]=(factor,847-(min(ix)+max(ix))*factor/2,159+i*162-(min(iy)+max(iy))*factor/2)
 pts=[p for f in shapes if f[1][:3] not in frames for r in f[3] for p in r]
 xs,ys=zip(*pts);x0,y0=min(xs),min(ys)
 scale=min(930/(max(xs)-x0),505/(max(ys)-y0))
 dx=500-(min(xs)+max(xs))/2*scale;dy=338-(min(ys)+max(ys))/2*scale
 def xy(p):return round(dx+p[0]*scale,2),round(dy+p[1]*scale,2)
 body='';circles=[]
 if insets:
  body+=text(847,78,'離島附圖（各圖比例尺不同）',17,'middle')
  for i,county in enumerate(islands):
   body+=f'<rect x="731" y="{92+i*162}" width="232" height="156" fill="white" stroke="#819997"/>'
   body+=text(847,238+i*162,county,16,'middle',part='place')
 for c,n,p,rings in shapes:
  key=c if world else n
  if world:n=WORLD_TW.get(c,n)
  v=values.get(key)
  project=xy
  if n[:3] in frames:
   factor,ox,oy=frames[n[:3]]
   def project(point):return round(ox+point[0]*factor,2),round(oy+point[1]*factor,2)
  path=''.join('M'+' '.join('%g,%g'%project(pt) for pt in ring)+'Z' for ring in rings)
  fill='#d7dddd' if v is None else '#e8f2ee' if symbol else colors[sum(v>=a for a in cuts)]
  tip=html.escape((key+' '+n if world else key)+' '+('缺資料' if v is None else fmt(v)+(' 人' if symbol and unit=='%' else unit)))
  body+=f'<path d="{path}" stroke="#52787b" stroke-width=".55" fill="{fill}" fill-rule="evenodd"><title>{tip}</title></path>'
  if symbol and v:
   x,y=xy(p);rad=22*math.sqrt(v/max(nums))
   circles.append((v,f'<circle cx="{x}" cy="{y}" r="{rad}" fill="#e87839" fill-opacity=".6" stroke="#ae512b"><title>{tip}</title></circle>'))
 body+=''.join(item for _,item in sorted(circles,reverse=True))
 if symbol:
  body+=text(34,627,'圓面積與數值成正比，灰色未列，淡綠無圓為零。' if unit!='%' else '圓面積與人數成正比，區內代表點並非住址，圓可能重疊。',part='legend')
  for i,ratio in enumerate([1,.25]):
   body+=f'<circle data-part="legend" cx="{625+180*i}" cy="622" r="{22*math.sqrt(ratio)}" fill="#e87839"/>'+text(658+180*i,628,fmt(max(nums)*ratio)+(' 人' if unit=='%' else unit),14,part='legend')
 else:
  legend=lambda v:fmt(v) if unit=="%" else f"{v:.4g}"
  for j in range(len(cuts)+1):
   label=('全部' if not cuts else ('< '+legend(cuts[0]) if j==0 else '≥ '+legend(cuts[-1]) if j==len(cuts) else legend(cuts[j-1])+'–<'+legend(cuts[j])))+('%' if unit=='%' else '')
   if method=='signed':label=['≤ −100','−99 至 −1','0','1 至 99','≥ 100'][j]+' 人'
   body+=f'<rect data-part="legend" x="{22+j*170}" y="613" width="19" height="19" fill="{colors[j]}"/>'+text(48+j*170,629,label,15 if unit=='%' else 12,part='legend')
  if world or len(values)<len(shapes):body+='<rect data-part="legend" x="880" y="613" width="19" height="19" fill="#d7dddd"/>'+text(906,629,'未配對',15,part='legend')
 info='Equal Earth · Natural Earth 1:50m · 邊界依底圖，無政治立場' if world else '北 ↑　TWD97 / TM2 121 · 內政部地政司 2025-10-31 村里界合併簡化'
 if trimmed:
  info+=' · 部分遠離島未繪'
 if unit=='%' and not world and not symbol and len(nums)>=5 and min(xs)*scale+dx>245:
  body+=text(26,165,'比例較高的地區',18,part='ranking')
  for i,(name,value) in enumerate(sorted(values.items(),key=lambda a:-a[1])[:5]):
   body+=text(26,207+i*34,name,15,part='place')+text(224,207+i*34,fmt(value)+'%',16,'end',part='value')
 body+=text(26,670,info+' · 教學示意，不供量距',15)
 note=f'配對 {len(nums)} 筆。'
 if insets:note+='連江、金門、澎湖以附圖顯示，位置已移動，各圖比例尺不同。'
 if trimmed:note+='為保持主圖可讀性，省略部分遠離島圖形，仍保留各行政區統計。'
 if world and set(values)-{i[0] for i in shapes}:note+='統計表有值但未配對的代碼為 '+ '、'.join(sorted(set(values)-{i[0] for i in shapes}))+'。灰色不代表零。'
 if method=='signed':note+='橙色為負、藍色為正，米白為零。固定以 100 人分級，呈現登記數之差，未校正人口規模。'
 elif not symbol:note+='使用固定門檻，非官方分類。' if method=='fixed' else '依有值圖形的排序分最多五組，相同數值不拆分。圖例四捨五入，跨圖宜用固定門檻。'
 return body,730,note
def special(kind,rows,opts):
 if kind=='climate':
  part=sorted([r for r in rows if r[0]==opts['place']],key=lambda r:int(r[3]))
  assert [int(i[3]) for i in part]==list(range(1,13))
  temp=[num(i[4]) for i in part];rain=[num(i[5])*d for i,d in zip(part,[31,28.24,31,30,31,30,31,31,30,31,30,31])]
  lo=math.floor(min(0,min(temp))/10)*10;hi=max(10,math.ceil(max(temp)/10)*10)
  peak=max(50,math.ceil(max(rain)/50)*50)
  body=text(45,96,'平均氣溫 °C',18,fill='#a34124',part='legend')+text(950,96,'估計月雨量 mm',18,'end','#157681',part='legend')
  for i in range(6):
   y=466-i*66;body+=f'<path d="M90 {y}H910" stroke="#d0dcdc"/>'+text(75,y+5,fmt(lo+(hi-lo)*i/5),16,'end',part='value')+text(925,y+5,fmt(peak*i/5),part='value')
  points=[]
  for j,(a,b) in enumerate(zip(temp,rain)):
   x=126+68*j;hh=b*330/peak;points.append(f'{x},{466-(a-lo)*330/(hi-lo)}')
   body+=f'<rect x="{x-20}" width="40" y="{466-hh}" height="{hh}" fill="#479ba4"><title>{a} °C / {b:.2f} mm</title></rect>'+text(x,494,str(j+1)+' 月',16,'middle',part='value')
  body+='<polyline fill="none" stroke="#b44829" stroke-width="4" points="'+' '.join(points)+'"/>'
  return body+text(40,538,'月雨量以平均日量乘該月平均天數估算，2 月按 28.24 日。'),600,'2001–2025 年格網平均，非測站觀測或 30 年標準常年值。'
 if kind=='pyramid':
  assert 2<=len(rows)<=26 and len({a for a,b,c in rows})==len(rows)
  peak=max(num(x) for _,b,c in rows for x in [b,c]);assert peak>0
  body=text(250,90,'男（人）',19,'middle',part='legend')+text(750,90,'女（人）',19,'middle',part='legend')
  for i,(a,b,c) in enumerate(rows[::-1]):
   assert a and len(a)<=10
   y=116+36*i;body+=text(500,y+17,a,16,'middle',part='value')
   for j,v in enumerate([num(b),num(c)]):
    assert v>=0 and v.is_integer()
    w=v/peak*322;x=568 if j else 432-w;fill=['#1b797c','#e79b50'][j]
    body+=f'<rect x="{x}" y="{y}" width="{w}" height="23" fill="{fill}"/>'+text(902 if j else 98,y+17,fmt(v),14,'start' if j else 'end',part='value')
  return body,175+36*len(rows),'共同尺度，兩側由中心零起算。請確認原表年齡由小到大且組距一致。'
 # Azimuthal equidistant on a sphere, centred on one public USGS epicentre
 assert len({r[0] for r in rows})==len(rows)
 center=next(r for r in rows if r[0]==opts['center'])
 lon,lat=map(math.radians,map(float,center[3:5]));rad=int(opts['km'])
 body='';hits=[]
 for r in rows:
  l,p=map(math.radians,map(float,r[3:5]));dl=l-lon
  bearing=math.atan2(math.sin(dl)*math.cos(p),math.cos(lat)*math.sin(p)-math.sin(lat)*math.cos(p)*math.cos(dl))
  d=12742*math.asin(math.sqrt(min(1,math.sin((p-lat)/2)**2+math.cos(lat)*math.cos(p)*math.sin(dl/2)**2)))
  if r[0]==center[0] or d>rad:continue
  hits.append(r[0]);x=292+205*d/rad*math.sin(bearing);y=320-205*d/rad*math.cos(bearing)
  body+=f'<circle cx="{x}" cy="{y}" r="6" fill="#cc602b"/>'+text(570,150+35*len(hits),r[0],part='place')+text(965,150+35*len(hits),fmt(d)+' km',anchor='end',part='value')
 body=f'<circle cx="292" cy="320" r="205" fill="#e6f4ef" stroke="#196869"/><circle cx="292" cy="320" r="6" fill="#083c4a"/>'+body+text(286,98,'北 ↑')+text(570,115,'範圍內其他震央 '+str(len(hits))+' 個',part='value')+text(25,567,'中心 '+center[0],part='place')+text(315,567,'半徑 '+str(rad)+' km',part='value')+text(520,567,'方位等距示意，含邊界，不計中心事件')
 return body,634,'球面距離，地球半徑 6,371 km。按事件代碼去重。僅顯著事件 mww 子集，不能估計發生頻率。'
def draw(mode,raw):
 d=json.loads(raw)
 if mode=="R3901":
  if isinstance(d,list) and len(d)==28 and 'D1C' in d[0]:
   assert all(r['NC']=='3' and r['D2C']=='93' and r['D3C']=='2022' and r['MN']=='Pessoas' for r in d[1:])
   series=[dict(localidade=dict(id=r['D1C'],nome=r['D1N']),serie={'2022':r['V']}) for r in d[1:]]
   d=[dict(id='93',unidade='Pessoas',resultados=[dict(series=series)])]
  a,=d
  assert a['id']=='93' and a['unidade']=='Pessoas'
  b,=a['resultados']
  rows=sorted((i['localidade']['id'],i['localidade']['nome'],i['serie']['2022']) for i in b['series'])
  assert len(rows)==len(set(i[0] for i in rows))==27
  assert hashlib.sha256(json.dumps(rows).encode()).hexdigest()=='fbe01934d2fa334e498f76719887265a6a686ae6e0c18e910c0b78c59010d9fa'
  pairs=[(n,int(v)) for k,n,v in rows if k!='53']
  note=f"27 個聯邦單位共 {sum(int(v) for _,_,v in rows):,} 人。排名排除聯邦區。"
  title='巴西人口前五州（人）｜2022 年普查'
  src='IBGE · SIDRA 4714 / 93 · R3901'
 elif mode=='C49':
  assert len(d)==29 and all(0<int(v)<=int(t) for n,y,t,v in d)
  pairs=[(n,100*int(v)/int(t)) for n,y,t,v in d]
  title='臺中市高齡人口比例前五區（%）｜2025 年底'
  src='內政部戶政司 · 77132 · C49 · 65 歲以上戶籍人口占比'
  note='依 29 區未四捨五入的比率排序。'
 else:
  pairs=[(r[0],float(r[3])) for r in d]
  title,src=('日韓年中人口（人）','SP.POP.TOTL · C03') if mode=='C03' else ('南亞三國人口密度（人／平方公里陸地）','EN.POP.DNST · C04')
  title+='｜2022 年'
  src='World Bank · WDI · '+src+' · CC BY 4.0'
  note='僅比較所列國家。完整署名與授權見 CSV。'
 pairs=sorted(pairs,key=lambda p:-p[1])[:5]
 h=120+len(pairs)*60
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" width="760" height="{h}" font-family="sans-serif" fill="#143748" font-size="21"><rect width="100%" height="100%" fill="white"/><text data-part="title" x="16" y="40" font-weight="bold" font-size="25">{title}</text>'
 for i,(n,v) in enumerate(pairs):
  y=70+i*60
  value=f'{v:,.0f}' if mode in ['R3901','C03'] else f'{v:,.2f}'
  svg+=f'<text data-part="place" x="16" y="{y+24}">{html.escape(n)}</text><rect x="195" y="{y}" width="{390*v/pairs[0][1]}" height="32" fill="#107766"/><text data-part="value" x="600" y="{y+24}">{value}</text>'
 svg+=f'<text x="16" y="{h-15}" font-size="16">{src} · GeoTeachAI</text></svg>'
 return json.dumps([svg,note,rows] if mode=="R3901" else [svg,note])
def graph(kind,raw,mode,meta,shapes):
 label,year,unit,source=meta
 if mode=='custom':
  data=list(csv.reader(io.StringIO(raw.strip()),strict=True))
  if not 3<=len(data)<=501 or any(len(r)!=2 for r in data):raise ValueError()
  x,y=data[0]
  if not all(0<len(v.strip())<=22 for v in (x,y)):raise ValueError()
  pairs=[(a.strip(),float(b)) for a,b in data[1:]]
  if not all(a and len(a)<=16 and math.isfinite(b) and abs(b)<=1e14 for a,b in pairs):raise ValueError()
  if kind=='bar' and (len(set(a for a,b in pairs))!=len(pairs) or min(b for a,b in pairs)<0):raise ValueError()
  title=y+' ｜ '+x
  credit='自備資料 · '+source
 else:
  rows=json.loads(raw)
  if mode=='C49':
   if kind=='scatter':
    x,y='戶籍總人口（人）','65 歲以上人口（人）'
    pairs=[(r[2],int(r[3])) for r in rows]
    title='臺中市 29 區｜2025 年底'
   else:pairs=[(n,100*int(v)/int(t)) for n,_,t,v in rows]
   credit='內政部戶政司 77132 · C49 · 2025 年底'
  else:
   pairs=[(a,float(v)) for a,_,_,v,*_ in rows]
   title=f'{label}（{unit}）｜{year}'
   credit=f'World Bank · WDI · {source} · CC BY 4.0 · {mode}'
 def txt(x,y,v,size=18,anchor='start',part=''):
  return f'<text data-part="{part}" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}">{html.escape(str(v))}</text>'
 def end(height,s,note):
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}" font-family="sans-serif" fill="#153846"><rect width="100%" height="100%" fill="white"/>'+s+txt(22,height-16,credit+' · GeoTeachAI',15)+'</svg>'
  return json.dumps([svg,note])
 if kind=='map':
  values=dict(pairs)
  if set(values)!=set(shapes) or len(values)!=29:raise ValueError()
  s=txt(25,38,'臺中市各區 65 歲以上戶籍人口比例｜2025 年底',26,part='title')
  colors=['#e2f4ec','#9bdcca','#4cb9ab','#167d82','#084758']
  for i,(name,v) in enumerate(sorted(pairs,key=lambda p:-p[1])):
   path,_=shapes[name]
   fill=colors[sum(v>=limit for limit in [15,18,21,24])]
   s+=f'<path d="{path}" fill="{fill}" stroke="#486b76" stroke-width=".8" fill-rule="evenodd"><title>{name} {v:.2f}%</title></path>'
   xx,yy=30+i//8*220,675+i%8*26
   s+=txt(xx,yy,name[3:],part='place')+txt(xx+164,yy,f'{v:.2f}%',18,'end',part='value')
  for i,v in enumerate(['低於 15%','15 至未滿 18%','18 至未滿 21%','21 至未滿 24%','24% 以上']):
   s+=f'<rect data-part="legend" x="{24+176*i}" y="602" width="22" height="22" fill="{colors[i]}"/>'+txt(51+176*i,620,v,16,part='legend')
  s+=txt(25,95,'北 ↑',20)+txt(22,903,'界線｜內政部地政司 2025-10-31 村里界合併簡化 · TWD97 / TM2 121 · 教學示意',15)
  return end(947,s,'29 區均完成配對。級距下限包含在內。界線與統計相差兩個月，僅供教學。')
 s=txt(25,42,title,23,part='title')
 if kind=='bar':
  top=max(v for _,v in pairs) or 1
  for i,(a,v) in enumerate(pairs):
   h=68+46*i
   s+=txt(20,h+21,a,16,part='place')+f'<rect x="285" y="{h}" width="{v/top*400}" height="28" fill="#107766"/>'+txt(705,h+21,f'{v:,.2f}'.rstrip('0').rstrip('.') if abs(v)>=.01 else f'{v:.4g}',17,part='value')
  return end(125+46*len(pairs),s,'依資料順序比較，長條由零起算。')
 pts=[(float(a),b) for a,b in pairs]
 if not all(math.isfinite(a) and abs(a)<=1e14 for a,b in pts):raise ValueError()
 if kind=='line' and any(a[0]>=b[0] for a,b in zip(pts,pts[1:])):raise ValueError()
 def span(vals):
  lo,hi=min(vals),max(vals)
  return (lo,hi) if hi>lo else (lo-1,hi+1)
 (l,r),(b,t)=map(span,zip(*pts))
 coords=[(145+700*(u-l)/(r-l),420-310*(v-b)/(t-b)) for u,v in pts]
 s+=txt(25,81,y,17,part='legend')+txt(480,492,x,18,'middle',part='legend')
 for j in range(5):
  yy=420-j*77.5
  s+=f'<path d="M145 {yy}H845" stroke="#d6e1e1"/>'+txt(135,yy+6,f'{b+(t-b)*j/4:.7g}',15,'end',part='value')+txt(145+175*j,448,f'{l+(r-l)*j/4:.7g}',15,'middle',part='value')
 if kind=='line':s+='<polyline fill="none" stroke="#087469" stroke-width="3" points="'+' '.join(f'{a},{v}' for a,v in coords)+'"/>'
 for (a,v),(u,w) in zip(coords,pts):s+=f'<circle cx="{a}" cy="{v}" r="5" fill="#107766"><title>{u}, {w}</title></circle>'
 return end(546,s,'共 '+str(len(pts))+' 筆。座標軸依資料範圍調整，關聯不能證明因果。')
def lesson_chart(entry,rows,shapes):
 opts=entry['params'];mode=entry['meta']['lesson'];title=entry['title']
 note=entry['meta']['limit'];credit=entry['credit'];body='';h=650
 if mode in ('trend','profile'):
  col=entry['meta']['column']
  table=[[r[0],r[col]] for r in rows]
  xs=[num(r[0]) for r in rows] if mode=='profile' else list(range(len(rows)))
  ys=[num(r[col]) for r in rows]
  assert len(xs)>1 and all(a<b for a,b in zip(xs,xs[1:]))
  lo,hi=min(0,*ys),max(0,*ys)
  if lo==hi:hi+=1
  def px(v):return 140+760*(v-xs[0])/(xs[-1]-xs[0])
  def py(v):return 495-400*(v-lo)/(hi-lo)
  for n in range(6):
   val=lo+(hi-lo)*n/5
   body+=text(124,py(val)+5,fmt(val),15,'end',part='value')+f'<path d="M140 {py(val)}H900" stroke="#bdd1c7"/>'
  body+=f'<path d="M140 {py(0)}H900" stroke="#516572" stroke-width="2"/>'
  body+='<polyline fill="none" stroke="#087469" stroke-width="3" points="'+' '.join(f'{px(x)},{py(y)}' for x,y in zip(xs,ys))+'"/>'
  for j,(x,y) in enumerate(zip(xs,ys)):
   label=html.escape(str(table[j][0]))
   body+=f'<circle cx="{px(x)}" cy="{py(y)}" r="4" fill="#0b7164"><title>{label} · {fmt(y)}</title></circle>'
   if j in {round(i*(len(xs)-1)/6) for i in range(7)}:body+=text(px(x),524,label,15,'middle',part='value')
  msg='沿線距離（公里） · 高程零線以下為負值，垂直軸放大，不能直接量坡度。' if mode=='profile' else ('月份' if opts['id']=='C06' else '年月' if opts['id']=='C55' else '年份')
  body+=text(520,565,msg,16,'middle',part='value')
  h=620
 elif mode=='density':
  vals={r[0]:num(r[3]) for r in rows}
  assert len(vals)==len(rows)==len(shapes)==368 and all(v>0 for v in vals.values())
  body,h,more=cartography(shapes,vals,'quantile',unit=' 人／平方公里')
  note+=more;table=[[r[0],r[3]] for r in rows]
 elif mode in ('grid','point','bounds','river','factory'):
  data=[];table=[]
  for r in rows:
   if mode=='grid':continue
   if mode=='bounds':
    x,X,y,Y=map(num,r[3:7])
    assert -180<=x<=X<=180 and -90<=y<=Y<=90
    table.append([r[0],f'經度 {x} 至 {X}°',f'緯度 {y} 至 {Y}°'])
   else:
    j=(3 if opts['id'].startswith('PH') else 1) if mode=='point' else int(mode=='river')
    x,y=map(num,r[j:j+2]);X,Y=x,y
    if mode=='point':assert abs(x)<=180 and abs(y)<=90
    table.append([r[0],r[j],r[j+1]] if j else r[:2])
   data.append((r[0],x,X,y,Y))
  xname,yname='經度（°）','緯度（°）'
  if mode=='river':xname,yname='主流長度（公里）','流域面積（平方公里）'
  if mode=='factory':xname,yname='年底（西元）','現有工廠（家）'
  if mode=='grid':
   a,b,c,d=-180,180,-90,90
   assert len(rows)==53
   table=rows
  else:
   def limits(pair):
    lo,hi=min(pair),max(pair);pad=(hi-lo)*.08 or 1
    return lo-pad,hi+pad
   a,b=limits([x for r in data for x in r[1:3]])
   c,d=limits([y for r in data for y in r[3:5]])
   if mode=='factory':a,b=data[0][1],data[-1][1]
   if mode in ('bounds','point'):a,b,c,d=max(a,-180),min(b,180),max(c,-90),min(d,90)
  def px(x):return 126+805*(x-a)/(b-a)
  def py(y):return 505-395*(y-c)/(d-c)
  body=text(25,80,yname,17,part='legend')+text(530,565,xname,17,'middle',part='legend')
  ticks=36 if mode=='grid' else 6
  for j in range(ticks+1):
   v=a+(b-a)*j/ticks
   if mode=='factory':v=round(v)
   xx=px(v)
   body+=f'<path d="M{xx} 110V505" stroke="#bfd9d6"/>'
   if mode!='grid' or j%3==0:body+=text(xx,532,f'{v:.5g}',14,'middle',part='value')
  ticks=18 if mode=='grid' else 5
  for j in range(ticks+1):
   v=c+(d-c)*j/ticks;yy=py(v)
   body+=f'<path d="M126 {yy}H931" stroke="#bfd9d6"/>'
   if mode!='grid' or j%3==0:body+=text(114,yy+4,f'{v:.5g}',14,'end',part='value')
  if mode=='grid':body+='<path d="M528.5 110V505 M126 307.5H931" stroke="#14645d" stroke-width="2"/>'
  if mode=='factory':
   assert all(r[1]==1968+j for j,r in enumerate(data))
   body+='<polyline points="'+' '.join(f'{px(x)},{py(y)}' for n,x,X,y,Y in data)+'" fill="none" stroke="#126e69" stroke-width="2"/>'
  for j,(name,x,X,y,Y) in enumerate(data):
   tip=html.escape(name+' · '+str(x)+' / '+str(y))
   if mode=='bounds':
    color=['#117364','#bf571c','#4d56a0','#8f376a','#755426','#386a92'][j%6]
    body+=f'<rect x="{px(x)}" y="{py(Y)}" width="{px(X)-px(x)}" height="{py(y)-py(Y)}" fill="{color}" fill-opacity=".12" stroke="{color}" stroke-width="2"><title>{html.escape(name)}</title></rect>'
    body+=text(34+j%3*318,635+28*(j//3),name,16,fill=color,part='place legend')
    h=730
   else:
    body+=f'<circle cx="{px(x)}" cy="{py(y)}" r="{3 if mode=="factory" else 5}" fill="#116c64"><title>{tip}</title></circle>'
    if mode=='point' and len(data)<=6:
     body+=text(px(x),py(y)-9,str(j+1),15,'middle')
     body+=text(28+j%3*320,630+28*(j//3),str(j+1)+' '+name,15,part='place legend')
     h=725
  caption={'bounds':'矩形只標示資料中圖形的經緯度外框，並非實際形狀或界線。','point':'東、北為正。兩軸分別縮放，不可在圖上量距。','grid':'每格 10°，東、北為正。180° 經線在左右兩側。','factory':'統計制度可能改變，家數不等同產值。','river':'每點為一筆河川資料。鹽水溪有同名紀錄，暫不列入。'}[mode]
  body+=text(28,597,caption,16,part='place')
 elif mode=='compare':
  col=entry['meta']['column'];place=entry['meta']['place'];k=opts['id']
  assert all(len(r)>col and num(r[col])>=0 for r in rows)
  table=[]
  for r in rows:
   if k=='C43' and r[2]!=place or k=='C54' and r[3]!=place:continue
   name=r[1] if k in ['C45','C46','C56','C57','C43','C78','C21'] else r[0]
   table.append([name,r[col]])
  assert table and len({n for n,v in table})==len(table)
  vals=[num(v) for n,v in table]
  top=100 if '百分比' in opts['metric'] else max(vals) or 1
  assert max(vals)<=top+.01
  h=143+len(vals)*34
  for j,(name,v) in enumerate(table):
   y=66+j*34
   body+=text(22,y+18,name,15,part='place')+f'<rect x="292" y="{y}" width="{470*num(v)/top}" height="23" fill="#126f66"/>'+text(785,y+18,fmt(num(v)),15,part='value')
  body+=text(22,h-48,'長條由零起算。來源定義與未列項目請見資料卡。',15)
 else:
  col={'bars':entry['meta'].get('column'),'rice':4,'zone':1,'labor':{'產業人數':1,'社福人數':2,'白領人數':3,'總人數':4}.get(opts.get('metric')),'vital':3}[mode]
  table=[[r[0].split('_')[-1],r[col]] for r in rows if mode!='zone' or r[0].split('_')[0]==opts['place']]
  assert table and len({r[0] for r in table})==len(table)
  vals=[num(r[1]) for r in table];lo,hi=min(0,*vals),max(0,*vals)
  scale=455/(hi-lo or 1);zero=310-lo*scale;h=140+len(table)*36
  for j,((name,v),value) in enumerate(zip(table,vals)):
   y=69+j*36
   body+=text(22,y+18,name,15,part='place')+f'<rect x="{min(zero,zero+value*scale)}" y="{y}" width="{abs(value*scale)}" height="23" fill="#0d7166"/>'+text(785,y+18,fmt(value),15,part='value')
  body+=f'<path d="M{zero} 58V{h-50}" stroke="#10343a"/>'
 return json.dumps([svg(text(24,37,title,21,part='title')+body+text(22,h-16,credit+' · GeoTeachAI',15),h),note,table])

def render(entry,raw,shapes,rows=None):
 opts=entry['params'];k=opts['id'];kind=opts['chart']
 title=entry['title'];src=entry['credit'];table=[]
 if isinstance(entry.get('meta'),dict) and entry['meta'].get('crop'):
  m=entry['meta'];col=m['column'];unit=m['crop_unit']
  ids={c:n for c,n,*_ in shapes}
  assert len(rows)==m['count']==len({r[1] for r in rows})
  assert all(ids[r[1]]==r[0] and num(r[2])>=0 and num(r[3])>=0 for r in rows)
  vals={r[0]:num(r[col]) for r in rows}
  body,h,note=cartography(shapes,vals,'quantile',symbol=True,unit=unit)
  body+=text(32,117,'數值較高的地區',19,part='ranking')
  for i,(name,v) in enumerate(sorted(vals.items(),key=lambda x:-x[1])):
   table.append([name,fmt(v)+unit])
   if i<5:body+=text(32,154+i*65,name,16,part='place')+text(32,178+i*65,fmt(v)+unit,17,fill='#99451f',part='value')
  note+='圓心為行政區代表點，非農田位置，圓可能重疊。'+m['limit']
  return json.dumps([svg(text(24,37,title,24,part='title')+body+text(22,h-16,src+' · GeoTeachAI',15),h),note,table])
 if isinstance(entry.get('meta'),dict) and 'lesson' in entry['meta']:return lesson_chart(entry,rows,shapes)
 if k.startswith('RG'):
  meta=entry['meta'];years=meta['years']
  start,end=opts.get('from',years[0]),opts.get('to',years[-1])
  assert start in years and end in years and start<end
  part=sorted((r for r in rows if r[1]==opts['country'] and start<=r[2]<=end),key=lambda r:r[2])
  assert [r[2] for r in part]==[y for y in years if start<=y<=end]
  line=kind=='line'
  if line:
   x,y='年份',meta['field']
   data=[(int(r[2]),num(r[meta['column']])) for r in part]
   table=[[r[2],r[meta['column']]] for r in part]
  else:
   x,y=meta['fields']
   data=[(num(r[3]),num(r[4])) for r in part]
   table=[[r[2],r[3],r[4]] for r in part]
  def axis(vals):
   low,high=min(vals),max(vals)
   return (low,high) if low!=high else (low-1,high+1)
  (a,b),(c,d)=map(axis,zip(*data))
  body=text(24,81,y,16,part='legend')+text(500,490,x,16,'middle',part='legend')
  title+=' · '+start+'–'+end
  for j in range(5):
   ty=420-76*j
   body+=f'<path d="M160 {ty}H920" stroke="#d6e1e1"/>'+text(149,ty+5,f'{c+(d-c)*j/4:.6g}',14,'end',part='value')
   if not line:body+=text(160+j*190,445,f'{a+(b-a)*j/4:.6g}',14,'middle',part='value')
  prior=None
  for row,(u,v) in zip(part,data):
   xx=160+760*(u-a)/(b-a);yy=420-304*(v-c)/(d-c)
   if line:
    body+=text(xx,445,row[2],14,'middle',part='value')
    if prior and u==prior[0]+1:body+=f'<path d="M{prior[1]} {prior[2]}L{xx} {yy}" stroke="#087469" stroke-width="3"/>'
    prior=u,xx,yy
   body+=f'<circle cx="{xx}" cy="{yy}" r="5" fill="#107766"><title>{row[2]} · {u}, {v}</title></circle>'
  h=565;note=f'共 {len(data)} 年。'
  if line:
   note+='首年 '+fmt(data[0][1])+'，末年 '+fmt(data[-1][1])+'。缺年不連線。百分比相減為百分點。'
  else:note+='每點代表一年。表格依序為年份、橫軸、縱軸。相關不代表因果。'
  return json.dumps([svg(text(24,37,title,22,part='title')+body+text(22,h-16,src+' · GeoTeachAI',15),h),note,table])
 if isinstance(entry.get('meta'),dict) and 'unit' in entry['meta']:
  unit=entry['meta']['unit']
  assert all(r[2]==opts['year'] for r in rows) and len(rows)==len({r[1] for r in rows})
  if kind=='map':
   body,h,note=cartography(shapes,{r[1]:num(r[3]) for r in rows},'quantile',world=True,unit=unit)
   table=[[r[0],r[3]] for r in rows]
  else:
   ranked=sorted(rows,key=lambda r:(-num(r[3]),r[1]))[:int(opts['top'])]
   table=[[r[0],r[3]] for r in ranked]
   vals=[num(r[3]) for r in ranked]
   low,high=min(0,*vals),max(0,*vals)
   scale=440/(high-low or 1);zero=240-low*scale
   h=145+len(vals)*46;body=''
   for j,(r,v) in enumerate(zip(ranked,vals)):
    y=70+j*46
    body+=text(22,y+20,r[0][:13],15,part='place')+f'<rect x="{min(zero,zero+v*scale)}" y="{y}" width="{abs(v*scale)}" height="26" fill="#087469"/>'+text(700,y+20,fmt(v),16,part='value')
   body+=f'<path d="M{zero} 60V{h-47}" stroke="#153c42"/>'
   note='僅比較有值經濟體。相同數值按代碼排序，末位並列可能未全部列出。'
  return json.dumps([svg(text(24,37,title,20,part='title')+body+text(22,h-16,src+' · GeoTeachAI',15),h),note,table])
 if k=='R3901':return draw(k,raw)
 if k=='custom':
  if kind=='map':
   world=opts['scale']=='world'
   keys={s[0] if world else s[1] for s in shapes}
   values={}
   for a,b in rows[1:]:
    a=a.strip().upper() if world else a.strip().replace('台','臺')
    if a not in keys or a in values or a.startswith('_') or not 0<=num(b)<=100:raise ValueError()
    values[a]=num(b)
   title=rows[0][1]+' · 百分比（%）'
   body,h,note=cartography(shapes,values,'quantile',False,world)
   return json.dumps([svg(text(24,37,title,24,part='title')+body+text(22,h-16,src+' · GeoTeachAI',15),h),note+' 灰色為未提供資料。',list(values.items())])
  if kind!='pyramid':
   s=io.StringIO();csv.writer(s).writerows(rows)
   return graph(kind,s.getvalue(),k,['','','',src],{})
  assert len(rows[0])==3 and rows[0][1:]==['男','女']
  rows=rows[1:]
  assert all(a and all(num(x)>=0 for x in [b,c]) for a,b,c in rows)
 elif k=='C49':
  if kind=='bar':return draw(k,json.dumps(rows))
  return graph(kind,json.dumps(rows),k,['','','',''],shapes)
 if kind in ['map','symbol']:
  if k=='C02':values={r[1]:num(r[3]) for r in rows};table=[[r[0],fmt(num(r[3]))+'%'] for r in rows]
  else:
   pop=population(k,rows,opts)
   values={name:(a if opts.get('metric')=='age65' else t) if kind=='symbol' else 100*a/t for name,(t,a) in pop.items()}
   if opts.get('county'):shapes=[s for s in shapes if s[1].startswith(opts['county'])]
   table=[[n,fmt(v)+('%' if kind=='map' else ' 人')] for n,v in sorted(values.items(),key=lambda row:-row[1])]
  body,h,note=cartography(shapes,values,opts.get('method','fixed'),kind=='symbol',k=='C02')
 elif kind in ['climate','pyramid','radius']:body,h,note=special(kind,rows,opts)
 elif kind=='points':
  body='';h=720
  for _,_,_,rings in shapes:
   path=''.join('M'+' '.join('%g,%g'%(500+x*.000026,335+y*.000026) for x,y in ring)+'Z' for ring in rings)
   body+=f'<path d="{path}" fill="#dae8de" fill-rule="evenodd"/>'
  for r in rows:
   lon,lat=math.radians(float(r[3])),math.radians(float(r[4]))
   theta=math.asin(math.sqrt(3)/2*math.sin(lat))
   a,b,c,d=1.340264,-.081106,.000893,.003796
   x=6371007*lon*2*math.sqrt(3)/3*math.cos(theta)/(a+3*b*theta**2+7*c*theta**6+9*d*theta**8)
   y=6371007*(a*theta+b*theta**3+c*theta**7+d*theta**9)
   body+=f'<circle cx="{500+x*.000026}" cy="{335-y*.000026}" r="6" fill="#c54b1e" stroke="white"><title>{html.escape(r[0])}</title></circle>'
   table.append([r[0],r[1][:10]+' UTC · '+r[6]+' mww'])
  note='每點一個顯著事件的震央，定位為概略位置，不代表所有地震或受災範圍。'
  body+=text(30,632,'每點一個震央 · 近一個月顯著事件 mww 子集 · Natural Earth · Equal Earth 概覽')
 else:return graph(kind,json.dumps(rows),k,entry['meta'],{})
 return json.dumps([svg(text(24,37,title,24,part='title')+body+text(22,h-16,src+' · GeoTeachAI',15),h),note,table])
