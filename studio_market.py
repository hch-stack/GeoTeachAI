"""Map reported vegetable/fruit origins. The residual always stays in the table."""
import hashlib
import json

MARKETS={'C45':('蔬菜','131727'),'C46':('水果','145735')}

def market_digest(k,rows):
    return hashlib.sha256((k+json.dumps(rows,ensure_ascii=False,separators=(',',':'))).encode()).hexdigest()

def configurations():
    from pathlib import Path
    def read(path):return json.loads(Path(path+'.json').read_text())
    cards=read('api/cards')
    result={}
    for k,(name,source) in MARKETS.items():
        rows=read('api/'+k)
        other,=[r for r in rows if r[1]=='其他']
        assert cards[k]['fields']==['年','來源地','公斤','占比百分比'] and cards[k]['links']==['https://data.gov.tw/dataset/'+source]
        limit=(f'僅標示單列的 11 縣市。「其他」{int(other[2]):,} 公斤（{float(other[3]):.2f}%）計入全表，不分配到個別縣市。'
               '未單列的縣市並非零交易。來源地不等於生產地，交易量不等於消費量。')
        result[k]=[dict(id=k,geo='county',area='臺灣縣市（已列來源地）',year='2025',
            title='2025 年臺北市'+name+'交易量｜按來源地（公斤）',metric=name+'交易量',kind='proportional',
            unit='公斤',layers=['rivers','latitude','rail','streams','places','weather'],limit=limit,
            credit='臺北市政府主計處 · '+source+' · 政府資料開放授權條款第 1 版 · GeoTeachAI 節錄',
            source=cards[k]['url'],signature=market_digest(k,rows))]
    return result

def render(cfg,rows,geo,overlay):
    k=cfg['id']
    if (k not in MARKETS or cfg['signature']!=market_digest(k,rows) or
        cfg['geo']!='county' or cfg['kind']!='proportional' or cfg['unit']!='公斤' or cfg['year']!='2025'):
        raise ValueError('請核對交易資料卡、版本與統計單位。')
    names={g[1] for g in geo}
    if len(names)!=22 or len(geo)!=22 or len(rows)!=12 or len({r[1] for r in rows})!=12:
        raise ValueError('縣市界線或交易來源不完整。')
    total=sum(num(r[2]) for r in rows)
    if total<=0 or {r[1] for r in rows}-names!={'其他'}:
        raise ValueError('無法核對來源地與總量。')
    table=[]
    values={}
    for year,name,weight,percent in rows:
        value=num(weight)
        if year!=cfg['year'] or value<0 or abs(100*value/total-num(percent))>.005:
            raise ValueError('年份、交易量或占比與原表不符。')
        table.append([name,weight+' 公斤',f'{float(percent):.2f}%'])
        if name=='其他':residual=f'其他（未落圖）　{int(value):,} 公斤，占全表 {float(percent):.2f}%'
        else:values[name]=value
    body,h,note=cartography(geo,values,'quantile',symbol=True,unit='公斤')
    body=text(24,36,cfg['title'],22,part='title')+body
    body+=text(24,h-22,residual,17,part='value')
    body+=text(24,h+4,'僅繪 11 個單列縣市。未列縣市不等於零，圓心為區域代表點。來源地不等於產地。',15)
    h+=49
    if cfg.get('layers'):
        # chart.cartography uses the full-width frame even for proportional symbols.
        body,h,layer_note=compose_layers(body,h,dict(cfg,kind='shade'),geo,overlay)
        note+=layer_note+'選錄站點與河段不代表貨物運輸路線。'
    body+=text(24,h-15,cfg['credit'],15)
    return json.dumps([svg(body,h),note+cfg['limit'],table],ensure_ascii=False)
