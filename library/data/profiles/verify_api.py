"""Optionally re-query sample profiles by country, avoiding a bulk download.
Both services are World Bank API routes; this is not independent corroboration.
"""
from pathlib import Path
import urllib.request, json, sys, time, math

base=Path(__file__).resolve().parent
sample='JPN CAF XKX MAC NZL PER CHN KAZ THA USA NCL SYC SAU RUS'.split()
def verify(cid):
    assert cid in json.loads((base/'names.json').read_text(encoding='utf-8'))
    p=json.loads((base/('REG'+cid+'.json')).read_text(encoding='utf-8'))
    assert p['source'].startswith('https://api.worldbank.org/v2/country/'+cid+'/indicator/')
    with urllib.request.urlopen(p['source'],timeout=22) as response:
        h,d=json.load(response)
    assert h['pages']==1 and h['total']==len(d)==len(p['rows'])*(len(p['fields'])-1)
    assert h['lastupdated']==p['version'],(cid,'WDI version changed; compare releases before updating')
    assert all(r['countryiso3code']==cid for r in d)
    route={(int(r['date']),r['indicator']['id']):r['value'] for r in d}
    for row in p['rows']:
        for field,v in zip(p['fields'][1:],row[1:]):
            w=route[row[0],field]
            if v is None or w is None:assert v is w
            else:assert math.isclose(v,w,rel_tol=1e-11,abs_tol=1e-12)
    print(cid,len(d),'cells matched')
if __name__=='__main__':
    for cid in (sys.argv[1:] or sample):
        verify(cid)
        time.sleep(0.25)
