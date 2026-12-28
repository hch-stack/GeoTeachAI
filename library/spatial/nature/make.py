"""From library/spatial/nature run python make.py [path/to/relief.json]."""
from pathlib import Path
from verify_noaa import load_grid
import csv, json, math, sys

FIELDS=['經度（度）','緯度（度）','沿線距離（公里）','高程（公尺）']
PROMPTS={
    '山地':'比較兩側高程變化，哪一段水平距離內落差最大？',
    '高原':'找出高地較平坦的區段，與兩側地形如何銜接？',
    '盆地':'判讀相對低地的位置，單一剖面能證明四周封閉嗎？',
    '平原':'哪一段地勢較平？判斷洪災風險還缺哪些資料？',
    '陸棚':'由較淺海域往深海，哪一段落差較大？',
    '海陸':'比較地表起伏與近岸海底起伏，如何查證海岸位置？',
    '海溝':'找出深凹處與鄰近高地，是否還需要板塊或地震資料判讀成因？',
    '海嶺':'哪些海底高地高於周圍海盆？另需何種資料判讀構造成因？',
    '冰面':'這條剖面代表冰面或基岩？測量冰厚時還需哪些觀測？'
}
def write(name,data):
    Path(name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')

def summary(values):
    return dict(n=len(values),min_m=min(values),max_m=max(values),mean_m=round(sum(values)/len(values),2),range_m=max(values)-min(values))

def publish(grid):
    cards=[]
    for line in Path('profiles.txt').read_text().splitlines():
        if not line or line.startswith('#'):continue
        if line.startswith('['):
            region=line[1:-1]
            continue
        place,feature,axis,pos,a,b=line.split()
        horizontal=axis=='lat'
        assert axis in ('lat','lon')
        offset=90 if horizontal else 180
        fixed=math.floor((float(pos)+offset)*4)
        start,stop=[(int(v)+270-offset)*4 for v in (a,b)]
        def point(i,j):
            u,v=(i,j) if horizontal else (j,i)
            assert 0<=u<1440 and 0<=v<720
            return [u/4-179.875,v/4-89.875,grid[v*1440+u]]
        pts=[point(i,fixed) for i in range(start,stop)]
        band=[point(i,j) for i in range(start,stop) for j in range(fixed-2,fixed+3)]
        lons,lats,values=zip(*band)
        step=6371.0088*math.radians(.25)*(math.cos(math.radians(pts[0][1])) if horizontal else 1)
        rows=[[x,y,round(i*step,3),z] for i,(x,y,z) in enumerate(pts)]
        code=f'NAT{len(cards)+1:03d}'
        card=dict(id=code,title=place+'｜'+('東西向' if horizontal else '南北向')+'高程剖面',region=region,
                  period='ETOPO 2022 版',unit='公尺',source='https://doi.org/10.25921/fd45-gt74',
                  license='CC0-1.0 · NOAA NCEI ETOPO 2022',
                  limit='0.25° 格心抽樣，EGM2008 基準，含冰面及海底。負值不必然是海域。非峰頂或最深值，非全區平均或單年觀測。',
                  csv=f'nature/{code}.csv',json=f'nature/{code}.json',count=len(pts),
                  axis=axis,feature=feature,question=PROMPTS[feature],
                  bbox=[min(lons)-.125,min(lats)-.125,max(lons)+.125,max(lats)+.125])
        stats=dict(profile=summary([r[3] for r in rows]),band=summary(values))
        write(code+'.json',dict(**card,fields=FIELDS,rows=rows,stats=stats,method='沿經緯線球面弧長。profile 為沿線格心，band 為 bbox 內五條平行線之格心，平均未按面積加權。'))
        with open(code+'.csv','w',encoding='utf-8-sig',newline='') as out:
            c=csv.writer(out,lineterminator='\n')
            c.writerow(FIELDS)
            c.writerows(rows)
        cards.append(card)
    write('index.json',cards)
    print(len(cards),'profiles',sum(i['count'] for i in cards),'profile samples')

if __name__=='__main__':publish(load_grid(sys.argv[1] if len(sys.argv)>1 else '../../../spatial/relief.json'))
