"""Rebuild only with pinned public files. Optional directory contains numbered inputs."""
import csv, json, sys, hashlib, io, math, zipfile
from pathlib import Path
from urllib.request import urlopen
from decimal import Decimal

root=Path(__file__).parent.resolve()
def read(p):return json.loads((root/p).read_bytes())
def save(p,d):(root/p).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
sources={int(s['id'][4:]):s for s in read('../../resources/index.json')}
pins=read('pins.json')
cards=[]

def get(i):
    blob=(Path(sys.argv[1])/str(i)).read_bytes() if len(sys.argv)>1 else urlopen(sources[i]['url'],timeout=45).read()
    assert hashlib.sha256(blob).hexdigest()==pins[str(i)],f'EXTG{i:02} changed, review before updating'
    return blob

def emit(i,key,topic,title,period,unit,limit,credit,fields,labels,rows):
    uid='CASE-'+key
    assert len(set(row[0] for row in rows))==len(rows)>0
    fields=fields.split()
    labels=labels.split()
    assert all(len(row)==len(fields)==len(labels) for row in rows)
    src=sources[i]
    card=dict(id=uid,title=title,region=topic,period=period,unit=unit,source=src['url'] if i!=5 else 'https://doi.org/10.25921/fd45-gt74',
              license=credit,limit=limit,csv='cases/'+uid+'.csv',json='cases/'+uid+'.json',count=len(rows))
    cards.append(card)
    save(uid+'.json',dict(**card,fields=fields,labels=labels,rows=rows,terms=src['terms'],credit=credit))
    with (root/(uid+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(labels+['期間','來源','署名','限制'])
        for row in rows:w.writerow(row+[period,card['source'],credit,limit])

def arc(p,q):
    x,y=map(math.radians,p)
    a,b=map(math.radians,q)
    h=math.sin((b-y)/2)**2+math.cos(y)*math.cos(b)*math.sin((a-x)/2)**2
    return 12742.0176*math.asin(math.sqrt(h))

def build():
    rows=[]
    for f in json.loads(get(2))['features']:
        assert f['geometry']['type']=='LineString'
        pts=f['geometry']['coordinates']
        dist=sum(arc(a,b) for a,b in zip(pts,pts[1:]))
        direct=arc(pts[0],pts[-1])
        assert 0<direct<=dist+1e-8
        rows.append([f['properties']['nhdplus_comid'],len(pts),round(dist,4),round(direct,4)])
    emit(2,'RIVER','河川','美國 USGS-05428500 上游主流河段長與端點距離','NLDI 服務快照，非觀測年','公里',
         '查詢距離 10 公里僅為搜尋參數，回傳完整河段可能超出範圍。各段球面距離近似，無河水流速或高程資訊。',
         'GeoTeachAI 依 USGS NLDI / NHDPlus 河網計算，僅提供衍生數值。USGS 美國政府公開資料，保留原機構署名。',
         'comid vertices length_km ends_km','NHDPlus編號 頂點數 沿線長度km 端點間最短球面距離km',rows)
    doc=json.loads(get(7))['success']
    assert doc['license']=='CC-BY 4.0'
    seq=sorted([a for a in doc['data'] if a['int_type']=='period' and any(t['timescale_id']==3 for t in a['timescales'])],key=lambda a:a['t_age'])
    assert len(seq)==22 and all(a['b_age']==b['t_age'] for a,b in zip(seq,seq[1:]))
    emit(7,'PERIOD','地質','地質年代｜各紀起訖與歷時','距今 0–2500 百萬年','百萬年',
         '取回應內 international periods 尺度 3，歷時為較老界減較新界。年代界線隨版本修訂，不能據此判定樣本年代。',
         'Macrostrat CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ · GeoTeachAI 篩選與計算',
         'period older_Ma younger_Ma duration_Myr','紀名 起始距今Ma 結束距今Ma 歷時百萬年',
         [[r['name'],r['b_age'],r['t_age'],float(Decimal(str(r['b_age']))-Decimal(str(r['t_age'])))] for r in seq])
    rows=[]
    for c in read('../../spatial/nature/index.json'):
        d=read('../../spatial/'+c['json'])
        z=[p[3] for p in d['rows']]
        h=max(z)-min(z)
        assert d['stats']['profile']['range_m']==h
        rows.append([c['id'],c['region'],c['title'],len(z),min(z),max(z),h])
    emit(5,'RELIEF','地形','全球 158 條高程剖面｜抽樣點高差','ETOPO 2022 版','公尺',
         '同一剖面的 0.25° 抽樣點最高減最低。各線長度與位置不同，不等於全區高差。含冰面及海底，不適合航海。',
         'NOAA NCEI ETOPO 2022 CC0 · GeoTeachAI 抽樣彙整','id region title samples min_m max_m range_m','剖面編號 區域 名稱 樣點數 最低m 最高m 高差m',rows)
    table=list(csv.reader(io.StringIO(get(10).decode())))
    assert table[0][3]=='Area RGI 7.0' and table[0][6]=='Count RGI 7.0'
    rows=[[a[0],a[1],int(a[3]),int(a[6])] for a in table[1:] if a[0].isdigit() and 1<=int(a[0])<=19]
    assert len(rows)==19 and sum(r[3] for r in rows)==int(table[-1][6])
    emit(10,'GLACIER','地形','全球冰川清冊 19 分區面積與數量','RGI 7.0，目標年代約 2000 年','平方公里、條',
         '清冊的冰川單元與面積取整值，不含南極大陸占位列和全球加總。清冊版本差異不能當作融冰量。',
         'RGI Consortium (2023), Randolph Glacier Inventory 7.0, doi:10.5067/F6JMOVY5NAVZ, CC BY 4.0 · GeoTeachAI 摘錄',
         'region name area_km2 count','分區碼 區域 面積km² 冰川單元數',rows)
    data=json.loads(get(11))
    assert {r['資料時間日期'][:4] for r in data}=={'2025'}
    rows=[]
    for species in sorted({r['欄位名稱'] for r in data}):
        counts={r['地區']:int(r['數值']) for r in data if r['欄位名稱']==species}
        total=counts.pop('臺中市')
        assert len(counts)==29 and len(data)==180
        rows.append([species,total,sum(counts.values()),total-sum(counts.values())])
    emit(11,'HERD','農業','臺中市家畜數｜市合計與 29 區列值之差','2025 年','頭',
         '原表部分區列值為零，原因未明。差額是市列減區列合計，不得分配至各區或推論真實零值。區碼重複，不可直接套圖。',
         '臺中市政府農業局 179019，政府資料開放授權條款第 1 版 · GeoTeachAI 彙整',
         'livestock city districts difference','家畜 市列頭數 逐區列值合計 市列減逐區合計',rows)
    z=zipfile.ZipFile(io.BytesIO(get(15)))
    records=list(csv.reader(io.StringIO(z.read('census2021-ts030-rgn.csv').decode())))
    assert [h.split(': ')[1] for h in records[0][3:]]==['Total','No religion','Christian','Buddhist','Hindu','Jewish','Muslim','Sikh','Other religion','Not answered']
    rows=[[r[2],r[1],*map(int,r[3:])] for r in records[1:]]
    assert len(rows)==10 and all(r[2]==sum(r[3:]) for r in rows)
    emit(15,'FAITH','文化','英格蘭九區與威爾斯普查｜宗教自我認同','2021 年','一般常住人口數（人）',
         '宗教題自願回答。計算占比要註明採全體或僅回答者，未填答與無宗教分列，不能推論個人信仰實踐。',
         'ONS via Nomis, Census 2021 TS030. Contains public sector information licensed under the Open Government Licence v3.0 · GeoTeachAI 摘錄',
         'code region total none christian buddhist hindu jewish muslim sikh other unanswered','區碼 地區 總人數 無宗教 基督宗教 佛教 印度教 猶太教 伊斯蘭教 錫克教 其他宗教 未回答',rows)
    save('index.json',cards)
if __name__=='__main__':build()
