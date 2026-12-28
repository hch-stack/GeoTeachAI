import json,gzip,csv,hashlib,io,sys,collections
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import parse_qs,urlsplit
from core_build import read,plots
def check(render):
    scope={}
    for p in ['chart','stat_plot','core_plot']:exec(Path(p+'.py').read_text(),scope)
    idx=read('core/index.json')
    ids=set()
    counts=collections.Counter()
    geo={k:Path('geo/'+k+'.json').read_text() for k in ['world','town']}
    for part in idx['batches']:
        path=Path('core')/part['url'].split('/')[-1]
        data=json.loads(gzip.decompress(path.with_suffix('.bin').read_bytes()))
        for c in read(path):
            k,g=c['id'],c['group']
            assert k not in ids
            ids.add(k)
            counts[g]+=1
            for ext in ['csv','json']:
                assert hashlib.sha256(data[k+'.'+ext].encode()).hexdigest()==c['sha256'][ext]
            payload=json.loads(data[k+'.json'])
            rows=payload if isinstance(payload,list) else payload['rows']
            table=list(csv.reader(io.StringIO(data[k+'.csv'].lstrip('\ufeff'))))
            assert len(table)-1==len(rows)==c['count']
            if g=='world':assert [[x if x!=None else '' for x in row] for row in rows]==table[1:]
            assert list(c['charts'])==plots(g,c,payload)
            for plot,url in c['charts'].items():
                assert parse_qs(urlsplit(url).query)=={'id':[k],'plot':[plot]}
                counts['maps' if g in ('world','taiwan','annual','ages') else 'lines']+=1
                if render:
                    try:
                        svg,note=json.loads(scope['core_chart'](c,payload,plot,geo.get('town' if g in ('taiwan','annual','ages') else g,'')))
                        assert ET.fromstring(svg).tag.endswith('svg') and k in svg
                    except Exception:
                        print(k,plot);raise
    assert ids=={r[0] for r in read('core/search.json')} and dict(counts)==idx['counts']
    print('PASS',len(ids),counts,render)
if __name__=='__main__':check('--render' in sys.argv)
