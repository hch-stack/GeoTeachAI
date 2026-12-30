from shapely.geometry import Polygon
from shapely.ops import polylabel
import json
from pathlib import Path
def read(k):return json.loads(Path('geo',k+'.json').read_text())
def poly(rings):
 polys=[Polygon(r).buffer(0) for r in rings if len(r)>=4]
 p=max(polys,key=lambda p:p.area)
 for q in polys:
  if q!=p and p.contains(q):p=p.difference(q)
 return max(getattr(p,'geoms',[p]),key=lambda p:p.area)
# Offline only. Reuses the reviewed GeoTeachAI boundary snapshots, no downloads.
from shapely.geometry import box
from shapely.ops import unary_union
root=Path('workshop')
names="""TWN 臺灣 JPN 日本 USA 美國 BRA 巴西 FRA 法國 CAN 加拿大
ZWE 辛巴威 ZMB 尚比亞 YEM 葉門 VNM 越南 VEN 委內瑞拉 UZB 烏茲別克 URY 烏拉圭 GBR 英國 ARE 阿拉伯聯合大公國 UKR 烏克蘭 UGA 烏干達 TKM 土庫曼 TUR 土耳其 TUN 突尼西亞 THA 泰國 TZA 坦尚尼亞 TJK 塔吉克 SYR 敘利亞 SWE 瑞典 SUR 蘇利南 SSD 南蘇丹 SDN 蘇丹 LKA 斯里蘭卡 ESP 西班牙 KOR 南韓 ZAF 南非 SOM 索馬利亞 SLE 獅子山 SRB 塞爾維亞 SEN 塞內加爾 SAU 沙烏地阿拉伯 RUS 俄羅斯 ROU 羅馬尼亞 POL 波蘭 PHL 菲律賓 PER 秘魯 PRY 巴拉圭 PNG 巴布亞紐幾內亞 PAK 巴基斯坦 OMN 阿曼 NOR 挪威 PRK 北韓 NGA 奈及利亞 NER 尼日 NIC 尼加拉瓜 NZL 紐西蘭 NPL 尼泊爾 NAM 納米比亞 MOZ 莫三比克 MAR 摩洛哥 MNG 蒙古 MEX 墨西哥 MRT 茅利塔尼亞 MLI 馬利 MYS 馬來西亞 MDG 馬達加斯加 LTU 立陶宛 LBY 利比亞 LBR 賴比瑞亞 LAO 寮國 KGZ 吉爾吉斯 KEN 肯亞 KAZ 哈薩克 JOR 約旦 ITA 義大利 IRL 愛爾蘭 IRQ 伊拉克 IRN 伊朗 IDN 印尼 IND 印度 ISL 冰島 HUN 匈牙利 HND 宏都拉斯 GUY 蓋亞那 GIN 幾內亞 GTM 瓜地馬拉 GRC 希臘 GHA 迦納 DEU 德國 GEO 喬治亞 GAB 加彭 FIN 芬蘭 ETH 衣索比亞 ERI 厄利垂亞 EGY 埃及 ECU 厄瓜多 DOM 多明尼加 GRL 格陵蘭 CZE 捷克 CIV 象牙海岸 COD 剛果民主共和國 COG 剛果共和國 COL 哥倫比亞 CHN 中國 CHL 智利 TCD 查德 CAF 中非共和國 CMR 喀麥隆 KHM 柬埔寨 MMR 緬甸 BFA 布吉納法索 BGR 保加利亞 BWA 波札那 BIH 波士尼亞與赫塞哥維納 BOL 玻利維亞 BEN 貝南 BLR 白俄羅斯 BGD 孟加拉 AZE 亞塞拜然 AUT 奧地利 AUS 澳洲 ARG 阿根廷 AGO 安哥拉 DZA 阿爾及利亞 AFG 阿富汗""".split()
countries=dict(zip(names[::2],names[1::2]))
def save(k,d):
 (root/(k+'.json')).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')

def build():
 index={}
 towns=read('town')
 def render(key,title,rows,labels,world=False):
  # Use all country rings. For town frames include nearby islands without allowing
  # faraway outliers to reduce urban areas to unreadable marks.
  by_id={k:r for k,_,_,r in rows}
  main={k:poly(by_id[k]) for k in labels}
  frame=unary_union(list(main.values())).envelope
  outlines=[r for rings in by_id.values() for r in rings if len(r)>=4 and (world or frame.intersects(Polygon(r)))]
  x=[x for r in outlines for x,_ in r];y=[y for r in outlines for _,y in r]
  x0,x1,y0,y1=min(x),max(x),min(y),max(y)
  s=1000/max(x1-x0,y1-y0)
  def xy(x,y):return round(s*(x-x0),3),round(s*(y-y0),3)
  points={}
  for k,p in main.items():
   t=polylabel(p,tolerance=5000 if world else 10)
   a,b=xy(t.x,t.y)
   from shapely.geometry import Point
   assert p.contains(Point(a/s+x0,b/s+y0))
   points[k]=[labels[k],a,b]
  path=''.join('M'+' '.join('%g,%g'%xy(*pt) for pt in r)+'Z' for r in outlines)
  credit=('Natural Earth 1:50m · 公眾領域 · Equal Earth 等積投影，界線依底圖呈現，不代表主權立場。' if world else '內政部地政司 · 2025-10-31 村里界合併簡化 · 政府資料開放授權條款第 1 版 · TWD97 TM2 121。')
  d=dict(title=title,w=xy(x1,y1)[0],h=xy(x1,y1)[1],points=points,layers=['borders'],required='borders',outline='world' if world else 'town',
         task='寫出國家或地區名稱' if world else '寫出鄉鎮市區名稱',credit=credit,
         hint='選錄國家與地區，點非首都。' if world else '境內代表點，遠方島礁可能省略。')
  index[key]=d
  save(key,dict(d,paths=dict(borders=path)))
 render('countries','世界國家與地區輪廓',read('world'),countries,True)
 for code,name,*_ in read('county'):
  subset=[r for r in towns if r[0].startswith(code)]
  render('town_'+code,name+('各區' if name.endswith('市') else '鄉鎮市'),subset,{k:n.removeprefix(name) for k,n,*_ in subset})
 assert sum(len(v['points']) for v in index.values())==len(countries)+368
 save('extra7',index)
 print(len(index),len(countries),len(towns))
if __name__=='__main__':build()
