"""Generate independently checkable pages and lossless WGS84 ring exports."""
from pathlib import Path
from hashlib import sha256
from spatial import zones
from direct32 import put,encode

def publish(site,packets):
    root=Path('direct')
    url=site+'direct/'
    indexes={}
    for key,p in packets.items():
        if not p['rows']:continue
        rows=p['rows']
        links=[]
        for i in range(0,len(rows),40):
            part=rows[i:i+40]
            file=f'rows/{key}-{i//40+1}.json'
            data=encode(dict(card=key,title=p['title'],period=p['period'],unit=p['unit'],fields=p['fields'],start=i+1,end=i+len(part),
              count=len(rows),source=p['source'],terms=p['terms'],credit=p['credit'],limit=p['limit'],info=site+'lite/'+key+'.txt',
              rows=part,next=url+f'rows/{key}-{i//40+2}.json' if i+40<len(rows) else None))
            put(root/file,data)
            links.append(dict(url=url+file,sha256=sha256(data.encode()).hexdigest()))
        indexes[key]=dict(count=len(rows),pages=links)
    put(root/'pages.json',encode(indexes))
    records={}
    groups={}
    for name,record in zones._data().items():
        kind=record[0]
        if kind=='basin':continue
        rings=zones.rings(name)
        data=encode(dict(name=name,kind=kind,crs='WGS84',order='longitude,latitude',fill='even-odd',rings=rings,**zones.source(name)))
        file='wgs/'+sha256(name.encode()).hexdigest()[:14]+'.json'
        put(root/file,data)
        records[name]=dict(url=url+file,sha256=sha256(data.encode()).hexdigest(),points=sum(map(len,rings)))
        groups.setdefault(kind,[]).append(name+' '+url+file)
    put(root/'wgs.json',encode(records))
    for kind,lines in groups.items():
        put(root/(kind+'-wgs.txt'),'WGS84 經度、緯度。教學簡化界線，非法律界址。環採奇偶填色。\n'+'\n'.join(sorted(lines))+'\n')
    put(root/'access.txt',f"""GeoTeachAI｜逐列讀取與經緯度界線
先按主題找卡號 {site}lite/index.json
有站內資料的卡，將 C49 換成卡號，從 {url}rows/C49-1.json 開始。每頁最多 40 列，核對欄位、期間、來源、限制。逐頁沿 next 到 null，列號必須連續且末列等於 count，才可說已讀完整表。不足時交代已讀頁與列號，不補零。完整分頁索引 {url}pages.json
巴西 R3901 只連線。AI 讀不到時請教師開 {packets['R3901']['routes'][0]['url']} ，核對成功後下載 27 筆資料交給 AI。排除聯邦區 53 只適用於州排名。
WGS84 查地名後取單區檔。每點順序為經度、緯度。rings 是環陣列，採奇偶填色，不是 GeoJSON Polygon 的單一外環。跨日界線應分段處理。非官方精密界址，勿直接用經緯度算面積。
縣市及臺灣 {url}county-wgs.txt
鄉鎮市區 {url}town-wgs.txt
世界國家及地區 {url}adm0-wgs.txt
全名與雜湊 {url}wgs.json
臺中市中區 {records['臺中市中區']['url']}
若需複製本站圖面座標請改讀 {url}start.txt 。兩套界線比例尺及名稱可能不同，不可照列序合併。
""")
