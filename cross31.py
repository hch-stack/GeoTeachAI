"""python cross31.py STAGING. Download one Macrostrat response per soil point when uncached."""
import json,sys,hashlib
from pathlib import Path
from urllib.request import urlopen
from spatial import analyze as a

def build(cache):
    cache.mkdir(exist_ok=True,parents=True)
    rows=[];urls=[]
    for f in a.load('soil')['features']:
        x,y=f['geometry']['coordinates']
        p=f['properties']
        url=f'https://macrostrat.org/api/v2/geologic_units/map?lat={y}&lng={x}'
        urls.append(url)
        path=cache/p['card']
        if not path.exists():
            with urlopen(url,timeout=30) as r:path.write_bytes(r.read())
        doc=json.loads(path.read_bytes())['success']
        assert doc['v']==2 and doc['license']=='CC-BY 4.0'
        g,=[v for v in doc['data'] if v['source_id']==154 and v['scale']=='tiny']
        assert 0<=g['t_age']<=g['b_age']<=4600
        tile,=[t for t in a.load('cover') if t['card']==p['card']]
        code=a.sample(tile,x,y)
        rows.append(dict(**p,x=x,y=y,cover=a.INDEX['cover']['classes'].get(str(code)),cover_code=code,unit=g['name'],lithology=g['lith'],young_ma=g['t_age'],old_ma=g['b_age'],map_id=g['map_id'],source_id=154,reference=doc['refs']['154'],url=url))
    assert len(rows)==20
    def save(filename,obj):
        b=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        Path('spatial',filename).write_bytes(b)
        return hashlib.sha256(b).hexdigest()
    sha=save('match31.json',rows)
    credit='Macrostrat CC BY 4.0 · Chorlton, Geological Survey of Canada, Open File 5529, DOI 10.4095/223767。GeoTeachAI 依同座標配對，僅取圖源 154 概略岩性與地質單元年代。'
    save('cross31.json',dict(rock=dict(title='岩性與年代',source=urls,credit=credit,period='地質圖單元',file='match31.json',sha256=sha)))
if __name__=='__main__':build(Path(sys.argv[1]))
