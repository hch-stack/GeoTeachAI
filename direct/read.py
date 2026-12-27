"""python read.py C49 districts 臺中市中區   or   python read.py R3901"""
import sys,json,hashlib
from pathlib import Path
from urllib.request import urlopen
SITE='https://hch-stack.github.io/GeoTeachAI/'
def get(url):
    if not url.startswith((SITE,'https://apisidra.ibge.gov.br/','https://servicodados.ibge.gov.br/')):raise ValueError('非預期來源')
    if url.startswith(SITE) and Path(__file__).with_name('index.json').exists():
        root=Path(__file__).resolve().parents[1]
        file=(root/url[len(SITE):]).resolve()
        if root not in file.parents:raise ValueError('路徑無效')
        return file.read_bytes()
    with urlopen(url,timeout=30) as r:return r.read()
def read(key,geo=None,code=None):
    idx=json.loads(get(SITE+'direct/index.json'))
    card=idx['cards'][key]
    if card['rows']:
        data=get(card['rows'])
        if hashlib.sha256(data).hexdigest()!=card['sha256']:raise ValueError('數值表校驗失敗')
        rows=json.loads(data)
    else:
        if key!='R3901':raise ValueError(key)
        try:
            data=json.loads(get(card['source'][1]))
        except (OSError,json.JSONDecodeError):
            item,=json.loads(get(card['source'][0]))
            if item['id']!='93' or item['unidade']!='Pessoas':raise ValueError('指標不合')
            group,=item['resultados']
            series=group['series']
            if any(r['localidade']['nivel']['id']!='N3' for r in series):raise ValueError('行政層級不合')
            records=[(r['localidade']['id'],r['localidade']['nome'],r['serie']['2022']) for r in series]
        else:
            if any((r['D2C'],r['D3C'],r['NC'],r['MC'])!=('93','2022','3','45') for r in data[1:]):raise ValueError('指標不合')
            records=[(r['D1C'],r['D1N'],r['V']) for r in data[1:]]
        if hashlib.sha256(json.dumps(sorted(records)).encode()).hexdigest()!='fbe01934d2fa334e498f76719887265a6a686ae6e0c18e910c0b78c59010d9fa':
            raise ValueError('IBGE 版本或明細變更，請複核')
        rows=[[k,name,int(v)] for k,name,v in records]
    if len(rows)!=card['count'] or any(len(r)!=len(card['fields']) for r in rows):raise ValueError('列數或欄數不合')
    result=dict(card=key,fields=card['fields'],rows=rows,info=card['info'])
    if geo:
        if code is None or geo not in card['geometry']:raise ValueError('此卡沒有這種底圖')
        g=json.loads(get(idx['boundaries'][geo]))
        matches=[v for k,v in g['items'].items() if code in (k,v[0])]
        if len(matches)!=1:raise ValueError('請指定唯一代碼或全名')
        name,stem,n,sha=matches[0]
        raw=b''.join(get(g['base']+stem+'-'+str(i)+'.txt') for i in range(1,n+1))
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('區界不完整或版本已變更')
        result.update(name=name,shape=json.loads(raw),format=g['format'],credit=g['credit'],source=g['source'],terms=g['terms'])
    return result
if __name__=='__main__':print(json.dumps(read(*sys.argv[1:]),ensure_ascii=False))
