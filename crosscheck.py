"""Recheck published WDI observations and contrast Brazilian census vs WDI population."""
from pathlib import Path
from urllib.request import urlopen
import math, json, csv, concurrent.futures
def load(url):
 with urlopen(url,timeout=45) as f:return json.load(f)
def fetch(url):
 m,rows=load(url)
 assert m['pages']==1 and m['sourceid']=='2'
 return url,{(r['countryiso3code'],r['date']):r['value'] for r in rows}
def contrast():
 ibge=json.load(open('api/cards.json'))['R3901']['links'][0]
 wb='https://api.worldbank.org/v2/country/BRA/indicator/SP.POP.TOTL?date=2022&format=json'
 [table]=load(ibge)
 assert table['id']=='93' and table['unidade']=='Pessoas'
 rows=table['resultados'][0]['series']
 assert len(rows)==len({r['localidade']['id'] for r in rows})==27 and all(r['localidade']['nivel']['id']=='N3' for r in rows)
 census=sum(int(r['serie']['2022']) for r in rows)
 m,[obs]=load(wb)
 assert obs['indicator']['id']=='SP.POP.TOTL' and obs['countryiso3code']=='BRA' and obs['date']=='2022'
 return dict(country='BRA',year=2022,unit='人',IBGE=census,WDI=obs['value'],difference=obs['value']-census,links=[ibge,wb],version=m['lastupdated'],note='IBGE 2022 常住人口普查加總含聯邦區。WDI 為年中人口估計。兩者時間與方法不同，來源可能共享普查基礎。差值為 WDI 減普查，不能當成人口成長、普查漏計或互相替代。')
if __name__=='__main__':
 refs=json.load(open('api/verified.json'))
 urls=sorted({u for r in refs.values() for u in r['original']})
 with concurrent.futures.ThreadPoolExecutor(4) as pool:series=dict(pool.map(fetch,urls))
 for k,d in refs.items():
  h,*rows=csv.reader(open('samples/'+k+'.csv',encoding='utf-8-sig'))
  assert len(rows)*len(d['codes'])==d['checks']
  for j,url in enumerate(d['original']):
   for r in rows:
    assert d['codes'][j] in r[-3] and math.isclose(series[url][r[1],r[2]],float(r[j+3]),rel_tol=1e-10,abs_tol=1e-11),(k,r[:3],url)
 print('WDI',sum(r['checks'] for r in refs.values()))
 actual=contrast()
 print(actual)
 assert actual==json.load(open('api/comparison.json')),'來源版本或數值改變，請人工複核'
