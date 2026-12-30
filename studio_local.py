"""Taiwan county and Taichung township maps. Browser loads chart.py and stat_plot.py first."""
import hashlib
import json

def local_signature(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def configurations():
    from pathlib import Path
    from studio_tw import configurations as official
    cards=json.loads(Path('api/cards.json').read_text())
    result=official()
    for card, entries in result.items():
        for item in entries:
            item.update(id=card,geo='county',layers=['rivers','latitude','rail','streams','places','weather'],metric=item['title'].split('縣市')[-1],
                        column=2,namecol=0,yearcol=1,filtercol=None,
                        signature=local_signature(json.loads(Path('studio-tw/'+card+'.json').read_text())))
    def add(k,year,credit,specs,yearcol=None,namecol=0,filtercol=None):
        city=k in ('C111','C54','C43')
        area='臺中市各區' if city else '六都' if k=='T3804' else '臺灣縣市'
        sig=local_signature(json.loads(Path('api/'+k+'.json').read_text()))
        for label,column,unit,*filterval in specs:
            result.setdefault(k,[]).append(dict(id=k,area=area,metric=label,title=year+' '+area+'｜'+label,
                geo='town' if city else 'county',kind='shade' if k=='C22' else 'proportional',
                year=year,unit=unit,limit=cards[k]['limit'],layers=['rivers','streams','places','rail','weather'] if city else ['rivers','latitude','rail','streams','places','weather'],
                credit=credit+' · 政府資料開放授權條款第 1 版 · GeoTeachAI 節錄',
                source='https://hch-stack.github.io/GeoTeachAI/data/'+k+'.html',
                column=column,namecol=namecol,yearcol=yearcol,filtercol=filtercol,
                filterval=filterval[0] if filterval else None,signature=sig))
    farm='臺中市政府農業局 · '
    census='行政院主計總處 · '
    add('C111','2025',farm+'91785',[('水稻種植面積',2,'公頃'),('水稻收穫面積',3,'公頃'),('糙米產量',4,'公斤')],1)
    add('C54','2025',farm+'91792',[('有機農作物栽培戶數',4,'戶','戶'),('有機農作物栽培面積',4,'公頃','公頃')],1,0,3)
    add('C43','2025',farm+'91787',[(crop+field,col,unit,crop) for crop in ['甘藍','馬鈴薯','蔥','芋','竹筍','西瓜']
        for field,col,unit in [('種植面積',3,'公頃'),('收穫面積',4,'公頃'),('產量',5,'公斤')]],0,1,2)
    add('C76','2020',census+'72639',[(s+'種植家數',i,'家') for i,s in enumerate(['八大類作物總','稻作','蔬菜','果樹'],2)],1)
    add('C77','2020',census+'72640',[(s,i,'家') for i,s in enumerate(['稻作種植家數','稻作未滿半公頃家數','稻作十公頃以上家數'],2)],1)
    add('C78','2020',census+'72659',[(s,i,'公頃') for i,s in enumerate(['可耕作地面積','灌溉面積','主要灌溉水源為地下水的面積','無灌溉面積'],2)],0,1)
    add('C22','2025','經濟部水利署 · 8316',[('每人每日生活用水相對指數',1,'指數')])
    add('C66','2018-12','內政部戶政司 · 77144',[('戶籍遷入人數',1,'人'),('戶籍遷出人數',2,'人')])
    add('T3804','2023-11','臺中市政府勞工局 · 84911',[(s,i,'人') for i,s in enumerate(['產業外籍勞工','社福外籍勞工','外籍白領人數','外籍勞工總人數'],1)])
    add('T3905','2018-04','內政部戶政司 · 77140',[('出生登記人數',1,'人'),('死亡登記人數',2,'人')])
    return result

def render(cfg,rows,geo,overlay):
    if cfg['signature']!=local_signature(rows):raise ValueError('資料內容與目錄版本不符。')
    k=cfg['id']
    town=k in ('C111','C54','C43')
    shade=k.startswith('TW') or k=='C22'
    if cfg['geo']!=('town' if town else 'county') or cfg['kind']!=('shade' if shade else 'proportional'):
        raise ValueError('資料與圖種或底圖不符。')
    shapes=[s for s in geo if s[1].startswith('臺中市')] if town else geo
    names={s[1] for s in shapes}
    if len(names)!=len(shapes) or len(names)!=(29 if town else 22):
        raise ValueError('行政區界線不完整。')
    if k=='T3804':names={'臺北市','新北市','桃園市','臺中市','臺南市','高雄市'}
    values={}
    table=[]
    for row in rows:
        if cfg['filtercol'] is not None and row[cfg['filtercol']]!=cfg['filterval']:continue
        if cfg['yearcol'] is not None and row[cfg['yearcol']]!=cfg['year']:raise ValueError('年份不符。')
        name=row[cfg['namecol']]
        val=row[cfg['column']]
        if name in values or num(val)<0:raise ValueError('地區重複或數值不適用。')
        values[name]=num(val)
        table.append([name,val+' '+cfg['unit']])
    if set(values)!=names:raise ValueError('地區未完全配對。')
    if cfg.get('focus'):
        shapes,values=focus_towns(cfg,shapes,values)
        table=[r for r in table if r[0] in values]
    body,h,note=cartography(shapes,values,'quantile',symbol=not shade,unit=cfg['unit'])
    if not shade:note+='圓面積與數值成正比，圖上為行政區代表點，位置非實際分布。零值無圓，灰色地區未列。'
    if cfg.get('layers'):
        # cartography uses the full-width frame for both shade and proportional symbols.
        body,h,layer_note=compose_layers(body,h,dict(cfg,kind='shade'),shapes,overlay)
        note+=layer_note
    title=(cfg['focus']+' ｜ ' if cfg.get('focus') else '')+cfg['title']+'（'+cfg['unit']+'）'
    result=svg(text(22,36,title,20,part='title')+body+text(22,h-16,cfg['credit'],14),h)
    return json.dumps([result,note+cfg['limit'],table])
