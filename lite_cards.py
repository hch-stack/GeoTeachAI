"""Put essentials first. Use the existing menu directly whenever it fits."""
from pathlib import Path
import json
from teaching_guide import SITE,save
LIMIT=2048
BASE=SITE+'quick/lite/'
OUT=Path('quick/lite')
def size(value):
    return len(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode())

def write(name,value):
    if size(value)>LIMIT:raise ValueError((name,size(value)))
    save(OUT/name,value)
    return BASE+name

def route_pages(m):
    """Only menus that overflow need pages. Each option is a complete registered URL."""
    k=m['id']
    parts=[]
    base={'id':k,'card':BASE+k+'.json'}
    group={}
    def flush():
        name=k+'-'+str(len(parts)+1)+'.json'
        url=write(name,{**base,'options':group})
        parts.append([next(iter(group)),next(reversed(group)),url])
    for slot,url in m['routes'].items():
        entry=[m['labels'][slot],url]
        if group and size({**base,'options':{**group,slot:entry}})>LIMIT:
            flush()
            group={}
        group[slot]=entry
    if group:flush()
    return parts

def pages(m):
    k=m['id']
    card={a:m[a] for a in ('id','title','period','unit','quality','check','csv','source','settings','menu','chart','count','restrictions','limit') }
    if m.get('proof'):
        proof=m['proof']
        card['proof']={a:proof[a] for a in ('date','scope')} if 'scope' in proof else proof
    if 'county_links' in m:card['county_links']=m['county_links']
    if m['group']=='annual':
        card['birth_death_months']=m['birth_death_months']
        card['migration']=m['source_by_slot']['net_moves']
        card['source']=m['sources']
    if 'gallery' in m:card['gallery']=m['gallery']
    if 'related_menu' in m:card['related_menu']=m['related_menu']
    # Source and terms remain intact in settings, including multiple measuring points.
    if size(card)>LIMIT-130:
        card.pop('limit')
    if m['routes']:
        options={s:[m['labels'][s],url] for s,url in m['routes'].items()}
        if size(dict(card,options=options))<=LIMIT:
            card['options']=options
        else:
            links=route_pages(m)
            depth=0
            while size(dict(card,pages=links))>LIMIT:
                if len(links)==1:raise ValueError((k,size(card)))
                depth+=1
                summary=[]
                for i in range(0,len(links),10):
                    batch=links[i:i+10]
                    url=write(f'{k}-i{depth}-{i}.json',dict(id=k,pages=batch))
                    summary.append([batch[0][0],batch[-1][1],url])
                links=summary
            card['pages']=links
    return write(k+'.json',card)

def publish(m,settings):
    OUT.mkdir(exist_ok=True)
    m.pop('lite',None)
    # Maintain every previously advertised property, including all long-form URLs.
    order=['id','title','period','unit','quality','csv','settings','restrictions','check','county_links',
           'birth_death_months','source_by_slot','source','gallery','limit','chart']
    first={k:m[k] for k in order if k in m}
    if m.get('proof'):first['proof']=m['proof']
    # Repeated provenance and supporting detail belong with the other definitions.
    if size(m)>LIMIT and m['group'] in ('profiles','regions','taiwan'):
        settings['facts']=m['facts']
        m['facts']={k:v for k,v in m['facts'].items() if k in ('rows','grain','basis','key','key_unique','missing')}
    if m['group']=='taiwan':
        if m['kind']=='choose':
            m['limit']=first['limit']='按指標及地區選圖。'
            m['guide']='同鍵配對，缺值勿補零。'
        for hint in m['methods'].values():
            hint['why']={'分級符號圖':'總量分組，點代表行政區。','正負分層設色圖':'總量差受人口基數影響。','分層設色圖（分位數）':'分位顯示相對位置，跨圖不可直接比色。'}.get(hint['chart'],hint['why'])

    first.update(labels=m['labels'],routes=m['routes'])
    full={**first,**m}
    if size(full)>LIMIT:
        lite=pages(m)
        full={'id':m['id'],'lite':lite,**full}
    save(Path('quick/draw')/(m['id']+'.json'),full)
