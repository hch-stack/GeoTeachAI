import chart,json,pathlib as p,xml.etree.ElementTree as et,sys
from functools import cache
@cache
def read(f):return json.load(open(f+'.json'))
for r in read('api/charts'):
 k=r['params']['id'];g=r['geo']
 if k=='R3901' and len(sys.argv)<2:continue
 raw=open(sys.argv[1]).read() if k=='R3901' else ''
 try:
  s=json.loads(chart.render(r,raw,read('geo/'+g if g!='districts' else g) if g else {},read('api/'+k) if not raw else None))[0]
  assert et.fromstring(s).tag.endswith('svg')
 except Exception as e:print(k,r);raise
for k in read('api/cards'):
 assert p.Path('data/'+k+'.html').is_file() and p.Path('cards/'+k+'.txt').is_file()
print('PASS',len(read('api/charts'))-int(len(sys.argv)<2))
assert read('index')['topics']==read('api/guide')['topics']
seen=[]
for t in read('index')['topics']:
 cards=read('api/'+t['browse_list'].split('/')[-1][:-5])
 assert len(cards)==t['browse_count']
 seen.extend(c['id'] for c in cards)
assert sorted(seen)==sorted(read('api/cards'))
