"""Build lossless, per-feature fragments with explicit projection and cardinality."""
import json,hashlib
from pathlib import Path

def encode(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def put(p,s):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(s,encoding='utf-8')

def build(site,packets):
    root=Path('direct')
    maps={}
    world_names=json.loads(Path("geo/world-tw.json").read_bytes())
    catalog={}
    for key,p in packets.items():
        catalog[key]={'count':p['count'],'access':p['access'],'rows':site+'api/'+key+'.json' if p['rows'] else None,'source':p['source'] if not p['rows'] else None,'fields':p['fields'],'info':site+'lite/'+key+'.txt','geometry':list(p['boundaries'])}
        if p['rows']:
            data=Path('api/'+key+'.json').read_bytes()
            assert json.loads(data)==p['rows']
            catalog[key]['sha256']=hashlib.sha256(data).hexdigest()
        for geo,b in p['boundaries'].items():
            if geo in maps:continue
            maps[geo]=site+'direct/'+geo+'.json'
            index={}
            items=b['shapes']
            records=items.items() if geo=='districts' else ((r[0],r) for r in items)
            for code,r in records:
                name=code if geo=='districts' else r[1]
                if geo=="world":name=world_names[code]  # Localize the index, not the lossless geometry fragments.
                data=encode(r)
                stem=code if geo!='districts' else next(x[0] for x in json.loads(Path('geo/town.json').read_bytes()) if x[1]==name)
                assert stem.replace('_','').isalnum() and code not in index
                parts=[data[i:i+9000] for i in range(0,len(data),9000)]
                for n,s in enumerate(parts,1):put(root/geo/f'{stem}-{n}.txt',s)
                index[code]=[name,stem,len(parts),hashlib.sha256(data.encode()).hexdigest()]
            put(root/(geo+'.json'),encode(dict(format=b['format'],coordinates=site+'geo/coordinates.json' if geo!='districts' else None,credit=b['credit'],source=b['source'],terms=b['terms'],base=site+'direct/'+geo+'/',rule='鍵為代碼（臺中為全名），值為 [全名,檔名,片數,sha256]。依序取 檔名-1.txt 到 檔名-N.txt，原樣串接後解析 JSON。',items=index)))
            short=[geo+'　'+b['format'],b['credit'],b['source'],'全名 | 第一片相對路徑 | 總片數，依序串接 -1.txt 至 -N.txt，片段不可當成完整邊界。']
            short.extend(f'{name} | {geo}/{stem}-1.txt | {n}' for name,stem,n,_ in index.values())
            put(root/(geo+'.txt'),'\n'.join(short)+'\n')
    assert len(catalog)==394
    put(root/'index.json',encode(dict(boundaries=maps,cards=catalog)))
    put(root/'start.txt','''只取一張表和指定區界
1. 卡號代入 '''+site+'''lite/C49.txt，讀欄名、期間和限制。完整數值表 '''+site+'''api/C49.json，每列欄位依卡片順序。不可把缺列補零。
2. 選下列地區索引，找到全名，依連結讀取所有片段。若只要首點，須明說僅取第一片。座標為繪圖用，非經緯度。county、town、world 與配套圖層還原投影時用 (x,-y)，不可用 abs。districts 不適用。詳見 https://hch-stack.github.io/GeoTeachAI/geo/coordinates.json
'''+''.join(f'{name} {site}direct/{g}.txt\n' for name,g in [('臺中','districts'),('縣市','county'),('鄉鎮','town'),('全球','world')])+'''3. 程式目錄 '''+site+'''direct/index.json，含逐卡筆數、數值網址與界線種類。地名與區碼不可錯配。Python 下載與校驗 '''+site+'''direct/read.py
4. 唯一連線卡 R3901 直接讀官方 27 筆，第一列是欄名。D1C 為代碼，D1N 為名稱，V 為常住人口。排名須排除聯邦區 53，總計保留。''' +packets['R3901']['source'][1]+'\n')
