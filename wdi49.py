"""Generate an explicit menu per WDI series. Legacy routes remain immutable."""
from pathlib import Path
from functools import lru_cache
from teaching_guide import SITE,load,save
from check_wdi48 import recommendations

RULES=recommendations()
HOLD={'WB-EG.ELC.RNWX.KH','WB-FP.WPI.TOTL'}
EXTRA=set(RULES)-HOLD
NONMAP={k for k in EXTRA if RULES[k]['method'] in ('base','local','score','signed')}
ENERGY={'WB-EG.ELC.RNWX.KH','WB-EG.ELC.RNWX.ZS'}
DIR=Path('quick/draw')
@lru_cache(None)
def places():
    return {r[0][3:]:r[4].split('（')[0] for r in load('core/search.json') if r[0].startswith('REG') and len(r[0])==6}

def publish(c,record,comparisons):
    k=c['id']
    review=record.get('chart_review')
    kind=RULES[k]['method'] if review else 'legacy'
    chart=review['chart'] if review else '分層設色圖'
    note=review['limit'] if review else '比較同一年各地的空間差異。先確認單位、分母與適用範圍，跨年不可直接比較色階。'
    routes=c['charts'].copy()
    labels={}
    default=None
    if k in ENERGY:
        note+=' 非水力再生能源原表有負值，請查核水力與抽蓄口徑。勿排名或視為實際負發電。'
    if k in HOLD:
        assert not routes and chart in ('資料表','暫緩製圖')
    elif review:
        if kind in ('base','local'):
            d=load('library/data/world/'+k+'.json')
            counts={r[0]:sum(v is not None for v in r[1:]) for r in d['rows']}
            slots=sorted(s for s,n in counts.items() if n>=3)
            default=max(slots,key=lambda s:(counts[s],s=='JPN'))
            labels={s:places().get(s,s)+' · '+s for s in slots}
        else:
            allowed=[(y,m if kind in ('relative','amount','rain') else n)
                     for y,n,m,u in review['coverage'] if (m>=30 and u>=2 if kind in ('relative','amount','rain') else n>=2)]
            peak=max(n for y,n in allowed)
            default=max(y for y,n in allowed if n>=peak*.85)
            slots=[default] if kind=='rain' else [y for y,n in allowed]
            labels={s:('長期平均（原表 '+s+' 欄）' if kind=='rain' else s+' 年') for s in slots}
            if kind in ('score','signed'):
                note+=' 圖中只列有值者最高與最低各至多五筆，並列依代碼排序。完整數列見表格。'
        routes={kind+'.'+s:c['page']+'&plot='+kind+'.'+s for s in slots}
        labels={kind+'.'+s:v for s,v in labels.items()}
        default=kind+'.'+default
        review['default_url']=routes[default]
    else:
        d=load('library/data/world/'+k+'.json')
        ns={y:sum(r[i]!=None for r in d['rows']) for i,y in enumerate(d['fields'][1:],1) if y in routes}
        default=max(y for y,n in ns.items() if n>=max(ns.values())*.85)
    if k in ENERGY:
        default=None
    url=SITE+'quick/draw/'+k+'.json'
    entry=dict(kind=kind,chart=chart,limit=note,default_url=routes.get(default),menu=url,count=len(routes))
    if k in comparisons:
        entry['comparison']=dict(source=SITE+'guide/cross49.json',scope=comparisons[k]['scope'],lineage=comparisons[k]['lineage'])
    if k in ENERGY:entry['anomaly']=SITE+'guide/energy49.json'
    DIR.mkdir(exist_ok=True,parents=True)
    save(DIR/(k+'.json'),dict(id=k,title=record['title_zh'],source=c['source'],csv=c['csv'],sha256=c['sha256']['json'],
        proof=record['quality']['proof'],**entry,routes=routes,labels=labels,default=default))
    record['browser']=entry
    record['recommend']['method']=chart+'。'+note
    if k in NONMAP or k in HOLD:
        record['recommend']['layers']={}
