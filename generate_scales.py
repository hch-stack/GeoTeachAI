"""Run with pyshp and https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_countries.zip (public domain)."""
import sys,json,shapefile
from pathlib import Path

def build(file):
    names=dict(zip(['Asia','Europe','Africa','North America','South America','Oceania','Antarctica'],
                   ['亞洲','歐洲','非洲','北美洲','南美洲','大洋洲','南極洲']))
    codes={}
    for r in shapefile.Reader(file).iterRecords():
        code=r.ISO_A3 if r.ISO_A3!='-99' else {'NOR':'NOR','FRA':'FRA'}.get(r.ADM0_A3,'_'+r.ADM0_A3)
        assert code not in codes
        codes[code]=names.get(r.CONTINENT,names.get(r.REGION_UN,'') if r.SUBREGION!='Seven seas (open ocean)' else '')
    assert set(codes)=={s[0] for s in json.loads(Path('geo/world.json').read_text())}
    Path('geo/continents.json').write_text(json.dumps(codes,ensure_ascii=False,sort_keys=True)+'\n')
if __name__=='__main__':
    build(sys.argv[1])
