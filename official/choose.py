"""Exact-label routing for AI clients. Python standard library, public data only."""
import argparse
import re
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

BASE='https://hch-stack.github.io/GeoTeachAI/'

def reader(path):
    # Use the published API even when the script is downloaded on its own.
    with urlopen(BASE+path,timeout=30) as r:
        if not r.geturl().startswith(BASE):
            raise ValueError('目錄網址已變更，請重新查證。')
        return json.load(r)

def choose(label,compare='',topic='',read=reader):
    label=label.strip().replace('台','臺')
    compare=compare.strip().replace('台','臺')
    route=read('official/route.json')
    if not label or (not re.search(r'(?<!\d)(19|20)\d{2}(?!\d)',label) and label not in read('studio/zh.json')):
        return dict(action='clarify',ask='請確認地區、年份、期間定義、指標及單位。')
    if label in route['series']:
        first=route['series'][label]
        if compare and compare not in first['compare']:
            return dict(action='stop',reason='僅限清單內同指標跨年相減或同年跨指標並列。')
        names=[label]+([compare] if compare else [])
        refs=read('official/sources.json')
        return dict(action='snapshot',map=first['compare'][compare] if compare else first['map'],
                    evidence=[refs[route['series'][n]['key']] for n in names],
                    note='僅選出已存節錄，未即時查證原表。不同指標只並列共同地區。')
    if compare:
        return dict(action='stop',reason='沒有完整配對，不能只取其中一項。')
    slug=read('studio/zh.json').get(label)
    if slug:
        m=read('studio/maps.json')[slug]
        return dict(action='builtin',record=m,note='先讀來源與限制再判斷是否符合需求。')
    result=dict(action='verify_external',guide=BASE+'official/',upload=route['upload'],
                note='以下只供找原表。先查授權、期間、地區、單位、分母及數值。未確認前不可製圖。')
    if topic.strip():
        terms=topic.split()
        cards=read('studio/catalog.json')
        matches=[r for r in cards.values() if all(t in r['title']+' '+r['topic'] for t in terms)]
        result.update(count=len(matches),candidates=[{k:r[k] for k in ['id','title','period','sources']} for r in matches[:5]])
    return result

def verify(result):
    """Only retrieve pre-reviewed upstream endpoints defined in convert.py."""
    if result['action']!='snapshot':
        raise ValueError('請先選到可查核的官方節錄。')
    if __package__:
        from . import convert
    else:
        import convert
    files={}
    for ref in result['evidence']:
        key=next((k for k,s in convert.SAMPLES.items() if s[0]==ref['download'] and list(s[1:])==[ref[x] for x in ['title','year','unit','kind','agency','source']]),None)
        if not key:
            raise ValueError('原表設定與轉換程式不一致。')
        rows=convert.official(key,convert.download(key))
        stream=io.StringIO(newline='')
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerows([convert.HEAD,*rows])
        content=stream.getvalue().encode('utf-8-sig')
        if hashlib.sha256(content).hexdigest()!=ref['csv_sha256'] or len(rows)!=ref['rows']:
            raise ValueError('原表與節錄不一致，停止輸出。')
        files[key+'.csv']=content
    return files

if __name__=='__main__':
    p=argparse.ArgumentParser(description='使用官方清單或中文目錄的完整圖名。查無資料時只列候選來源。')
    p.add_argument('label')
    p.add_argument('--compare',default='')
    p.add_argument('--topic',default='')
    p.add_argument('--verify',action='store_true',help='下載原表並核對全部數值，寫出新檔。需同目錄的 convert.py。')
    args=p.parse_args()
    result=choose(args.label,args.compare,args.topic)
    if args.verify:
        files=verify(result)
        if any(Path(f).exists() for f in files):p.error('輸出檔已存在，請換空目錄。')
        for f,content in files.items():
            with open(f,'xb') as out:out.write(content)
        result.update(note='已按官方原表重建並核對全部節錄值。同源複核，非第二來源。',files=list(files))
    print(json.dumps(result,ensure_ascii=False,indent=2))
