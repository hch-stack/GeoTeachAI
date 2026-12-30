"""Rebuild rank/*.json from local published snapshots. Python 3.10+."""
import base64
import csv
import json
import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'rank'


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def csv_rows(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        head, *rows = csv.reader(f)
    assert all(len(row) == len(head) for row in rows), path
    return head, rows


def save(path, obj):
    file = OUT / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def number(v):
    try:
        d = Decimal(str(v).strip())
        return d if d.is_finite() else None
    except InvalidOperation:
        return None


def audit(period, metric, unit, pairs, compact=False, blocked=''):
    """All entries retain source order. Compare decimal values before any display rounding."""
    names = [s for s, _ in pairs]
    values = [number(v) for _, v in pairs]
    valid = [i for i, v in enumerate(values) if v is not None]
    valid.sort(key=values.__getitem__, reverse=True)
    g = dict(period=period, metric=metric, unit=unit, valid=len(valid), missing=len(values)-len(valid))
    reason = blocked
    if len(set(names)) != len(names) or not all(names):
        reason = '比較對象缺名或重複，無法唯一識別'
    elif len(valid) < 2:
        reason = reason or '同組有效值不足兩筆'
    if reason:
        g['reason'] = reason
        return g
    ranks = [0] * len(names)
    previous = None
    for pos, i in enumerate(valid, 1):
        if values[i] != previous:
            rank = pos
            previous = values[i]
        ranks[i] = rank
    for k, i in [('max', valid[0]), ('min', valid[-1])]:
        g[k] = dict(value=str(pairs[i][1]), names=[names[j] for j in valid if ranks[j] == ranks[i]])
    if compact:
        g['rank64'] = base64.b64encode(bytes(ranks)).decode()
    else:
        g['rank'] = ranks
        g['value'] = [str(v) if r else None for (_, v), r in zip(pairs, ranks)]
    return g


def publish(index, ids, key, scope, source, groups, note=''):
    datasets = []
    labels = []
    for (period, field, unit), pairs in groups.items():
        g = audit(period, field, unit, pairs)
        names = [s for s, _ in pairs]
        if names not in labels:
            labels.append(names)
        g['labels'] = labels.index(names)
        datasets.append(g)
    publish_data(index, ids, key, dict(scope=scope, source=source, note=note,
                                       labels=labels, groups=datasets))


def publish_data(index, ids, key, data):
    file = 'data/' + key + '.json'
    save(file, data)
    good = sum('reason' not in g for g in data['groups'])
    for id_ in ids:
        entry = index[id_]
        entry.update(file=file, groups=len(data['groups']), comparable=good)
        if good:
            entry['status'] = 'ranked'
            entry.pop('reason', None)
        else:
            entry.update(status='unavailable', reason=data['groups'][0]['reason'])


def unavailable(entry, reason):
    entry.update(status='unavailable', reason=reason)


def packets(cards):
    excluded = {
        'T3802': '計畫分區含不同層級', 'EQ01': '各地震事件時間不同',
        'Q04': '原表未指定觀測年', 'T3903': '只有位置與站碼', 'N10': '經緯線為定位參考',
    }
    for path in sorted((ROOT/'api/tables').glob('*.json')):
        x = read(path)
        k, h, rows = x['card'], x['fields'], x['rows']
        assert len(rows) == x['count'] and all(len(r) == len(h) for r in rows)
        if k in excluded or k.startswith(('HT', 'PH', 'R24','V01')):
            unavailable(cards[k], excluded.get(k, '地圖定位或圖載資料，缺共同觀測期間'))
            continue
        if k in ('A3701', 'C55', 'G-GE5106', 'T04', 'T3803'):
            unavailable(cards[k], '單一對象的時間序列，每期只有一筆')
            continue
        groups = defaultdict(list)
        scope = h[0]
        note = x['limit']
        for r in rows:
            period, unit, name = x['period'], x['unit'], r[0]
            if k in ('C06', 'G-NT04'):
                scope = '觀光據點' if k == 'C06' else '測站'
                for i in range(1, len(h)):
                    groups[period+' '+h[0]+r[0], x['title'], unit].append((h[i], r[i]))
                continue
            if h[0] in ('經濟體', '地區'):
                period, name = r[2], r[0]+' '+r[1]
                for i in range(3, len(h)):
                    if h[i] == '單位':
                        continue
                    m = re.search('（([^（）]+)）$', h[i])
                    u = r[-1] if h[-1] == '單位' else (m[1] if m else unit)
                    groups[period, x['title'] if h[i]=='數值' else h[i], u].append((name, r[i]))
                continue
            if k.startswith('CL'):
                period += ' '+r[3]+'月'
                cols = {4:'°C', 5:'毫米／日'}
            elif k.startswith('ZE'):
                cols = {1:'公尺'}
            elif k.startswith('FARM'):
                scope = '縣市' if k.endswith('C') else '鄉鎮市區'
                cols = {2:'公頃', 3:'公斤'}
            elif k.startswith('T36'):
                cols = {1:'人', 2:'平方公里', 3:'人／平方公里'}
            elif k == 'C54':
                groups[r[1],r[2],r[3]].append((name,r[4]))
                continue
            elif k == 'C43':
                scope, name = h[1], r[1]
                for i in (3,4,5):
                    groups[r[0], r[2]+h[i], '公斤' if i==5 else '公頃'].append((name,r[i]))
                continue
            elif k in ('C45','C46','C56','C57','C78','C21'):
                scope, name = h[1], r[1]
                if k != 'C21':
                    period = r[0]
                cols = dict.fromkeys(range(2,len(h)), unit)
                if k in ('C45','C46'):
                    note += ' 本排名排除合併類別「其他」。'
                    if name == '其他':
                        continue
                    cols = {2:'公斤',3:'%'}
            elif k in ('C08','C41','C42','C49','C76','C77','C111'):
                period = r[1]+('年底' if h[1]=='年底' else '')
                cols = dict.fromkeys(range(2,len(h)), unit)
                if k == 'C111':
                    cols = {2:'公頃',3:'公頃',4:'公斤'}
            elif k in ('C22','C47','C58','C66','T3804','T3905'):
                cols = dict.fromkeys(range(1,2 if k=='C47' else len(h)), unit)
            else:
                raise ValueError(k)
            for i,u in cols.items():
                groups[period,h[i],u].append((name,r[i]))
        publish(cards,[k],k,scope,'../api/tables/'+path.name,groups,note)


def official():
    index = {}
    for path in sorted((ROOT/'official/groups').glob('*.json')):
        for x in read(path).values():
            k = x['key']
            assert k not in index
            index[k] = dict(title=x['label'])
            source = 'official/'+x['csv'].split('/')[-1]
            h, rows = csv_rows(source)
            assert h[:2] == ['地區','數值'] and len(rows) == x['rows']
            assert all(r[2:5] == [x['title'],x['year'],x['unit']] for r in rows)
            groups = {(x['year'],x['title'],x['unit']):[(r[0],r[1]) for r in rows]}
            scope = dict(town='鄉鎮市區',world='經濟體',county='縣市')[x['scope']]
            publish(index,[k],'official-'+k,scope,'../'+source,groups,x['limit'])
    return index


def world(cards, x, source, h, rows):
    k = x['id']
    assert h[0]=='economy' and all(y.isdigit() for y in h[1:])
    blocked = ''
    if re.search(r'\bLCU\b|local currency|national currency',x['title']+' '+x['unit'],re.I):
        blocked = '本幣單位隨經濟體而異'
    elif re.search('base year varies|different base years',x['title'],re.I):
        blocked = '基準年因經濟體而異'
    groups = []
    for i, year in enumerate(h[1:],1):
        pairs = [(r[0],r[i]) for r in rows]
        groups.append(audit(year,x['code'],x['unit'],pairs,True,blocked))
    publish_data(cards,[k],k,dict(scope='經濟體',source=source,groups=groups,note=x['limit']))


TW = dict(population='戶籍人口',area_km2='面積',density='人口密度',births='出生',
          deaths='死亡',natural_change='自然增減',move_in='遷入',move_out='遷出',
          net_moves='淨遷移',age0_14='幼年人口',age15_64='工作年齡人口',age65='高齡人口',
          senior_pct='高齡占比',dependency_ratio='扶養比')
UNITS = dict(area_km2='平方公里',density='人／平方公里',senior_pct='%',dependency_ratio='每百名工作年齡人口')
WEATHER = dict(mean_C=('月均溫','°C'),precip_mm=('月降水','毫米'),wet_days=('雨日','天'),
               tmax_C=('日最高均溫','°C'),tmin_C=('日最低均溫','°C'))


def core(cards):
    series = defaultdict(lambda:defaultdict(list))
    members = defaultdict(list)
    for batch in read('core/index.json')['batches']:
        for x in read('core/'+batch['url'].split('/')[-1]):
            k, group = x['id'], x['group']
            cards[k] = dict(title=x['title'])
            path = 'library/'+x['csv'].split('/library/')[-1]
            source = '../'+path
            h, rows = csv_rows(path)
            assert len(rows)==x['count'], k
            if group=='world':
                world(cards,x,source,h,rows)
                continue
            groups = defaultdict(list)
            scope = '鄉鎮市區'
            if group in ('annual','ages','taiwan'):
                for r in rows:
                    for i,key in enumerate(h):
                        if key in TW:
                            groups[r[2],TW[key],UNITS.get(key,'人')].append((r[0],r[i]))
            elif group=='nature':
                scope = h[2]
                groups[x['period'],h[3],'公尺'] = [(r[2],r[3]) for r in rows]
            elif group=='cases':
                if k=='CASE-PERIOD':
                    unavailable(cards[k],'地質年代跨越不同時期')
                    continue
                scope = h[0]
                start = {'CASE-HERD':1,'CASE-FAITH':2,'CASE-RIVER':2,'CASE-RELIEF':4,'CASE-GLACIER':2}[k]
                for i in range(start,h.index('期間')):
                    unit = {'CASE-HERD':'頭','CASE-FAITH':'人','CASE-RIVER':'公里','CASE-RELIEF':'公尺',
                            'CASE-GLACIER':'平方公里' if i==2 else '個'}[k]
                    groups[x['period'],h[i],unit] = [(r[1] if k=='CASE-FAITH' else r[0],r[i]) for r in rows]
                if k=='CASE-FAITH':
                    scope=h[1]
            elif group in ('profiles','regions'):
                if k in ('ZONE-WLD','ZONE-AFE','ZONE-AFW'):
                    unavailable(cards[k],'世界或非洲子區與其他區域重疊')
                    continue
                members[group].append(k)
                for r in rows:
                    for i in range(3,13):
                        u = h[i].split('（')[-1].rstrip('）')
                        series[group][r[2],h[i],u].append((k+' '+r[0],r[i]))
                continue
            elif group in ('climate','baseline','weather','weatherplus'):
                if group=='weatherplus':
                    group='weather'
                members[group].append(k)
                for r in rows:
                    for i,key in enumerate(h):
                        if key in WEATHER:
                            series[group][r[3]+' '+r[4]+'月',*WEATHER[key]].append((k,r[i]))
                continue
            else:
                raise ValueError(k)
            publish(cards,[k],k,scope,source,groups,x['limit'])
    for group, groups in series.items():
        scope = dict(regions='七大區域',profiles='經濟體').get(group,'測站')
        note = '同系列各卡依期間、欄名分組，原表按卡號查閱。'
        if scope == '測站':
            note += '各站有效年數可不同。'
        if group == 'regions':
            note += '排除世界與非洲兩個重疊子區。'
        publish(cards,members[group],group,scope,'../core/search.json',groups,note)


def main():
    cards = {k:dict(title=x['title']) for k,x in read('api/cards.json').items()}
    for entry in cards.values():
        unavailable(entry,'來源指引或即時查詢，無本站表格快照')
    packets(cards)
    core(cards)
    urls = read('tables/cards.json')
    assert set(cards)==set(urls)
    for key, url in urls.items():
        cards[key]['card'] = '../'+url.split('/GeoTeachAI/')[-1]
    extra = official()
    counts = {s:sum(c['status']=='ranked' for c in index.values())
              for s,index in [('cards',cards),('official',extra)]}
    save('index.json',dict(ranked=counts,cards=cards,official=extra,
        rules='file 相對於 rank/。按同期間、同指標、同尺度降冪競賽排名（1、1、3）。僅計原表列，缺值與非有限值記 0 名，不補零。精度以快照為準。一般組依 labels[group.labels] 對應 rank、value 陣列。世界指標 rank64 解 Base64 後每位元組為來源 CSV 同列名次（略表頭），按 period 取值。source 相對於 rank/。'))
    (OUT/'index.html').write_text(HTML, encoding='utf-8')
    size = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(counts,len(cards),len(extra),size)
    assert size <= 25_000_000


HTML = r"""<!doctype html>
<html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>排名與缺值查核｜GeoTeachAI</title>
<style>
body{margin:2em auto;max-width:54rem;padding:0 1rem;color:#17394a;font:1rem/1.65 system-ui;overflow-wrap:anywhere}
h1,h2{line-height:1.3}h1{font-size:1.85rem}h2{font-size:1.25rem}a{color:#00665b}form{display:flex;gap:.4rem}
input,button,select{min-width:0;max-width:100%;padding:.65rem;font:inherit;border:1px solid #709093;border-radius:5px;background:white}
input{flex:1}button{background:#00665b;color:white;cursor:pointer}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid #d7e2e5;text-align:left;padding:.45rem}td:last-child,th:last-child{text-align:right}
th{position:sticky;top:0;background:#e8f2ef}tr.focus,#summary{background:#eef6eb}#summary{padding:1rem}#links a{margin-right:1rem}
</style>
<main>
<a href="../">GeoTeachAI 首頁</a> · <a href="index.json">查核索引 JSON</a>
<h1>排名與缺值查核</h1>
<p id="counts">載入卡片索引中…</p>
<form id="search"><input aria-label="卡號、官方資料鍵或關鍵字" id="query" placeholder="卡號、官方資料鍵或關鍵字" required><button>查詢</button></form>
<p>例如 <a href="?id=C02">C02 高齡占比</a>、<a href="?id=AGE2025">AGE2025 年齡結構</a>、<a href="?id=world">官方可耕地占比</a></p>
<p>同期間、指標及尺度分組。依本站快照數值由高到低排名，同值並列後跳號（1、1、3）。僅計原表列，空白、非數值和非有限值不排名。未收錄的地區不計入缺值。極值限本組，名次不代表優劣。</p>
<section id="result" aria-live="polite"></section>
</main>
<script>
const el=id=>document.getElementById(id), result=el('result');
function add(tag,txt,parent=result){
 const n=document.createElement(tag);n.textContent=txt;parent.append(n);return n
}
async function get(file,asText=false){
 const r=await fetch(file);if(!r.ok)throw Error(file);return asText?r.text():r.json()
}
async function run(){
 const {cards,official,ranked}=await get('index.json');
 el('counts').textContent=Object.keys(cards).length+' 張卡中有 '+ranked.cards+' 張可比較。另有 '+ranked.official+' 份可比較的官方分年資料。';
 const all={...cards,...official};
 const q=new URLSearchParams(location.search).get('id')||'C02';
 el('query').value=q;
 const id=Object.keys(all).find(k=>k.toLowerCase()===q.toLowerCase());
 if(!id){
  const matches=Object.keys(all).filter(k=>(k+' '+all[k].title).toLowerCase().includes(q.toLowerCase()));
  add('p','找到 '+matches.length+' 筆，最多列出前 100 筆。');
  for(const k of matches.slice(0,100))add('a',k+' '+all[k].title,add('div','')).href='?id='+encodeURIComponent(k);
  return
 }
 const c=all[id];add('h2',id+' '+c.title);
 const links=add('p','');links.id='links';
 if(c.card)add('a','資料卡',links).href=c.card;
 if(c.reason)add('p','無法排名。'+c.reason);
 if(!c.file)return;
 add('a','查核 JSON',links).href=c.file;
 const d=await get(c.file);
 add('a','來源資料',links).href=d.source;
 add('p',d.scope+' · '+d.note);
 const sel=add('select','');sel.setAttribute('aria-label','期間與指標');
 d.groups.forEach((g,i)=>add('option',g.period+' ｜ '+g.metric+(g.metric.includes(g.unit)?'':'（'+g.unit+'）'),sel).value=i);
 const out=add('section','');
 let csv;
 if(d.groups.some(g=>g.rank64))csv=(await get(d.source,true)).trimEnd().split(/\r?\n/).map(row=>row.split(','));
 function render(){
  out.replaceChildren();
  const g=d.groups[sel.value];
  const summary=add('div','有效 '+g.valid+' 筆，缺值 '+g.missing+' 筆',out); summary.id='summary';
  if(g.reason){add('p',g.reason,summary);return}
  let names=d.labels?.[g.labels], values=g.value, ranks=g.rank;
  if(g.rank64){
   const col=csv[0].indexOf(g.period);
   names=csv.slice(1).map(r=>r[0]);values=csv.slice(1).map(r=>r[col]);ranks=Array.from(atob(g.rank64),v=>v.charCodeAt(0))
  }
  for(const [txt,e] of [['最高',g.max],['最低',g.min]])add('div',txt+' '+e.value+' '+g.unit+' ｜ '+e.names.join('、'),summary);
  const here=names.findIndex(n=>n.split(' ')[0]===id);
  if(here>=0)add('b',id+(ranks[here]?' 第 '+ranks[here]+' 名，數值 '+values[here]:' 缺值'),summary);
  const t=add('table','',out),head=add('tr','',add('thead','',t)),body=add('tbody','',t);
  for(const s of ['名次',d.scope,g.unit])add('th',s,head);
  const order=names.map((_,i)=>i).sort((a,b)=>(ranks[a]||Infinity)-(ranks[b]||Infinity));
  for(const i of order){
   const row=add('tr','',body);if(i===here)row.className='focus';
   add('td',ranks[i]||'—',row);add('td',names[i],row);add('td',ranks[i]?values[i]:'缺值',row)
  }
 }
 sel.onchange=render;render()
}
el('search').onsubmit=e=>{e.preventDefault();location.search='?id='+encodeURIComponent(el('query').value.trim())};
run().catch(()=>add('p','資料讀取失敗。請使用網站或本機 HTTP 伺服器開啟。'))
</script></html>
"""


if __name__=='__main__':
    main()
