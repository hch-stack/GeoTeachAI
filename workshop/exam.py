"""Browser Python extension of sheet.py. One quota per topic, then group by compatible map."""
if __name__!='__main__':
    from workshop.sheet import sheet,deal,require,json

def balanced_draw(pool,n,seed,items,k,maps):
    """Choose between deterministic draws without changing quotas or forced overlap."""
    def features(ids):
        labels=[items[i]['name'] for i in ids]
        if k=='monthly':
            temps=[maps[k][i][0] for i in ids]
            return [sum(min(t)<0 for t in temps),sum(t.count(max(t))>1 for t in temps)]
        if k=='profile':
            zs=[maps['sections'][i]['z'] for i in ids]
            return [sum(max(z)//1000 for z in zs),sum(sum(a<b>c for a,b,c in zip(z,z[1:],z[2:])) for z in zs)/5]
        pts=[items[i]['ll'] for i in ids]
        return [n-len(set(labels)),sum(len(s) for s in labels)/5,
                sum(y<0 for x,y in pts),sum(abs(y)>23.44 for x,y in pts)]
    def score(pair):
        return sum(abs(x-y) for x,y in zip(*map(features,pair)))
    draws=(deal(pool,n,seed+suffix,True,limit=len(items)) for suffix in ['']+[':'+str(j) for j in range(1,16)])
    return min(draws,key=score)

def plan(config,courses,banks,maps=None):
    course=next((c for c in courses if c['id']==config['course']),None)
    require(course and config['grade'] in course['grades'],'請確認年級與課綱主題。')
    require(config['level'] in ('easy','normal','hard'),'請確認難度。')
    counts=config['counts']
    require(counts and set(counts)<=set(course['topics']),'這個課綱組合不支援指定題目。')
    pools=config.get('pools',{})
    require(isinstance(pools,dict) and set(pools)<=set(course['topics']),'題庫含其他課程的題點。')
    for k,pool in pools.items():
        require(isinstance(pool,list) and len(set(pool))==len(pool) and set(pool)<=set(banks[k]['items']),'題點無效或重複。')
    groups={}
    for k,n in counts.items():
        b=banks[k]
        require(type(n)==int and 1<=n<=min(6,len(b['items'])),'題數超出範圍。')
        pool=pools.get(k,list(b['items']))
        require(n<=len(pool),'已教題點不足，請減少題數或增加勾選。')
        a,z=deal(pool,n,config['seed']+':'+k,True,limit=len(b['items']))
        # For three-question sets, pair corresponding climate types and wind regimes.
        if k not in pools and n==3 and k in ('climate','wind'):
            strata=[('CL05','CL14'),('CL10','CL11'),('CL15','CL17')] if k=='climate' else [('ne','se'),('west','wests'),('sw','winter')]
            pairs=[deal(pair,1,config['seed']+':'+k,True) for pair in strata]
            a,z=([pair[f][0] for pair in pairs] for f in (0,1))
            a=deal(a,n,config['seed']+':A',True)[0]
            z=deal(z,n,config['seed']+':B',True)[0]
            if all(next(i for i,p in enumerate(strata) if x in p)==next(i for i,p in enumerate(strata) if y in p) for x,y in zip(a,z)):
                z=z[1:]+z[:1]
        elif config.get('balance')=='1' and config.get('pair'):
            a,z=balanced_draw(pool,n,config['seed']+':'+k,b['items'],k,maps)
        groups.setdefault(b['group'],[]).extend(zip([k]*n,a,z))
    # Keep identical section breaks for A and B. Separate near-coincident dots.
    pages=[]
    for group,rows in groups.items():
        if group in ('monthly','profile','zones','potential'):
            pages.extend([group,[row]] for row in rows)
            continue
        current=[]
        for row in rows:
            def close(other,form):
                p,q=[banks[r[0]]['items'][r[form]]['xy'] for r in (row,other)]
                return sum((x-y)**2 for x,y in zip(p,q))<21**2
            if len(current)==6 or any(close(other,f) for other in current for f in (1,2)):
                pages.append([group,current])
                current=[]
            current.append(row)
        pages.append([group,current])
    return pages

def exam_page(cfg,banks,maps,number,form,mode,pages):
    g,rows=pages[number]
    if g in ('monthly','profile','zones','potential'):
        if __name__!='__main__':from workshop.practice import draw_practice as draw
        else:draw=draw_practice
        code=rows[0][1 if form=='A' else 2]
        return draw(cfg,g,banks[g]['items'][code],code,maps,number,len(pages),form,mode)
    tw=g=='tw'
    base='tw' if tw else 'world'
    raw=maps[base]
    topic,title,task,hint,credit={
      'tw':('relief','臺灣地形與水系','寫出地理名稱','山峰指所屬山脈，河段選錄。','GeoNames CC BY 4.0 · NOAA ETOPO 2022 · 水利署 RIVERLIN 政府資料開放授權條款第 1 版'),
      'water':('water','世界水域','寫出水域名稱','點為水域內的代表位置。','Natural Earth 5.1.2 · 選錄河段、湖岸與運河，海峽為代表點'),
      'landforms':('relief','世界地形','寫出地形區名稱','代表點不界定範圍。','Natural Earth · NOAA ETOPO 2022（15′ 取樣）'),
      'plates':('plates','世界板塊','寫出兩側板塊','PB2002 模型，非斷層圖。','Peter Bird (2003) / Hugo Ahlenius, Nordpil · ODC-By 1.0'),
      'currents':('flow','世界洋流','寫出洋流名稱','年平均流線，非漂流軌跡。','NOAA Global Drifter Program CC BY 4.0 · 局部流線為格網內插，等長箭頭只表流向'),
      'wind':('flow','行星風系與季風','寫出風帶或季風','箭頭指吹往方向。','理想風帶與亞洲季風示意 · 月份分別標示，非同一時刻的觀測風場'),
      'climate':('coast','世界氣候與自然植被','寫氣候與典型植被','植被為區域典型，非現況。','NASA POWER 2001–2025 · 一月／七月日均雨量 mm · 氣候與植被為教學概括')
    }[g]
    layers=list(dict.fromkeys(['coast',topic]))
    if tw and 'tw_rivers' in cfg['counts']:layers.append('rivers')
    if g=='tw' and 'tw_rivers' in cfg['counts']:
        hint='河川以選錄河段為準，山峰指所屬山脈。'
    if g=='currents':layers.append('drift')
    if cfg['level']!='hard':layers.append('tropic' if tw else 'equator')
    if cfg['level']=='easy':layers.append('borders')
    pts,cues,flow={},{},{}
    for row in rows:
        k=row[0]
        idx=row[1 if form=='A' else 2]
        item=banks[k]['items'][idx]
        uid=k+'.'+idx
        pts[uid]=[item['name'],*item['xy']]
        if g=='wind':flow[uid]=item['flow']
        if g=='currents':flow[uid]=maps['observations'][idx]
        if g=='climate':cues[uid]=item['cue'] if cfg['level']=='easy' else item['cue'].split()[-1]
        elif g=='wind':cues[uid]=item['source']
        elif g in ('tw','water') and cfg['level']!='hard':cues[uid]=banks[k]['title'].replace('臺灣五大','').replace('臺灣主要','')
    paths=raw['paths'].copy()
    for file in {'tw':['tw_ranges','tw_rivers'],'water':['water'],'landforms':['landforms'],'plates':['plates'],'currents':['drift']}.get(g,[]):paths.update(maps[file])
    data=dict(raw,base=base,title=f'{number+1} / {len(pages)}　'+title,paths=paths,points=pts,layers=layers,
              required=topic,flow=flow,task=task,hint=hint,credit=credit,cues=cues,wind=g=='wind')
    rivers=[(v[2],chr(65+j)) for j,(id,v) in enumerate(pts.items()) if id.startswith(('river.','tw_rivers.'))]
    if len(rivers)>1 and cfg['level']=='hard' and mode!='blank':
        # Projected north is up on both bases. Skip indistinguishable latitudes.
        ordered=sorted(rivers)
        if ordered[1][0]-ordered[0][0]>raw['h']*.025:
            data['instruction']='最北河段：'+ordered[0][1] if mode=='key' else '另圈出最北河段代號'
    if g=='climate':data['instruction']='一月／七月雨量 mm/日'
    query=dict(region=base,box=[0,0,raw['w'],raw['h']],pool=list(pts),layers=layers,n=len(pts),
        draw='fixed',seed='0',form='A',pair=False,mode=mode,labels='abc',custom='',layout='side',
        style=cfg['style'],title=True,crop=False,notes=[],moves={},legend=True)
    data['examForm']=('甲卷' if form=='A' else '乙卷')+'  /  ' if cfg['pair'] else ''
    return sheet(data,query)['svg']
