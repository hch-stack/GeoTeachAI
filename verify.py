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
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
class Check(HTMLParser):
 def handle_starttag(self,t,attrs):
  url=dict(attrs).get('href','')
  if not url:return
  u=urlsplit(urljoin('https://hch-stack.github.io/GeoTeachAI/'+str(file),url))
  if u.netloc!='hch-stack.github.io':return
  assert u.path.startswith('/GeoTeachAI/'),u
  if 'custom=1' in u.query:assert u.path=='/GeoTeachAI/',file
  assert p.Path(u.path[12:] or 'index.html').exists(),u
for file in [*p.Path('data').glob('*.html'),*p.Path('topics').glob('*.html'),*map(p.Path,['index.html','ai.html','charts.html','directory.html','compare.html','atlas.html','quick.html'])]:
 Check().feed(file.read_text())
