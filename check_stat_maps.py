from pathlib import Path
from functools import lru_cache
import json,xml.etree.ElementTree as ET,collections
from urllib.parse import urlparse,parse_qs
import chart

@lru_cache(None)
def read(p):return json.loads(Path(p+'.json').read_text())
def check():
    scope=vars(chart).copy()
    exec(Path('stat_plot.py').read_text(),scope)
    counts=collections.Counter()
    for key,cfg in read('api/stat-all').items():
        try:
            assert parse_qs(urlparse(cfg['url']).query)=={'map':[key]}
            assert read('api/stat-maps/'+cfg['id'])[key]==cfg
            if cfg.get('metric') in ('density','rate'):assert cfg['kind']=='shade'
            if cfg['kind']=='shade':assert cfg['unit'] not in ('人','公斤','公頃')
            geo=read('geo/'+cfg['geo']) if cfg.get('geo') else []
            if cfg.get('region'):geo=[g for g in geo if read('geo/continents').get(g[0])==cfg['region']]
            data=read('api/'+cfg['id']) if geo else read('spatial/relief')
            result,note,table=json.loads(scope['stat_render'](cfg,data,geo,cfg['credit']))
            assert table and ET.fromstring(result).tag.endswith('svg')
            if cfg['kind']=='symbol':assert result.count('<circle ')>=sum(float(r[1].split()[0].replace(',',''))>0 for r in table)
            if cfg['kind']=='dot':assert sum(int(r[2].split()[0]) for r in table)==result.count('<circle ')
            if cfg['id']=='C49':assert ['臺中市東勢區','25.43%'] in table
            counts[cfg['kind']]+=1
        except Exception:
            print(key);raise
    print(counts)
if __name__=='__main__':check()
