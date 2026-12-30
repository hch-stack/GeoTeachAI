"""Exact-label routing for AI clients. Python standard library, public data only."""
import argparse
import re
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode

BASE='https://hch-stack.github.io/GeoTeachAI/'

def reader(path):
    # Use the published API even when the script is downloaded on its own.
    with urlopen(BASE+path,timeout=30) as r:
        if not r.geturl().startswith(BASE):
            raise ValueError('目錄網址已變更，請重新查證。')
        return json.load(r)

def full_name(r):
    return r['year']+'年'+{'town':'臺灣鄉鎮市區','county':'臺灣縣市','world':'全球'}[r['scope']]+r['title']

def map_url(refs):
    params={'官方':full_name(refs[0])}
    if len(refs)==2:params['比較']=full_name(refs[1])
    return BASE+'?'+urlencode(params)+'#map'

def normalize(label):
    text=re.sub(r'\s+','',label.replace('台','臺').replace('–','-').strip('。！'))
    text=re.sub(r'^(?:請)?(?:幫我)?(?:繪製|畫出|畫|製作)?(?:一張)?','',text)
    text=text.replace('臺灣各鄉鎮市區','臺灣鄉鎮市區').replace('臺灣各縣市','臺灣縣市').replace('全球各國','全球')
    text=text.replace('全年產量','全年收量')
    text=text.removesuffix('地圖')
    text=text.replace('全球各國','全球').replace('世界各國','全球')
    text=text.replace('臺灣各鄉鎮','臺灣鄉鎮')
    text=re.sub('臺灣鄉鎮(?!市區)','臺灣鄉鎮市區',text)
    text=text.replace('年底臺灣鄉鎮市區','年臺灣鄉鎮市區年底')
    text=text.replace('年底高齡人口比例','年底戶籍65歲以上人口占比')
    return text.replace('人均GDP（當期美元）','平均每人國內生產毛額').replace('GDP（當期美元）','國內生產毛額')

def choose(label,compare='',topic='',read=reader):
    label=label.strip().replace('台','臺')
    compare=compare.strip().replace('台','臺')
    finder=read('official/finder.json')
    labels={}
    for row in finder['series']:
        for year in row['years']:
            name=normalize(year+'年'+row['label'])
            if name in labels:raise ValueError('目錄有重複名稱。')
            labels[name]=(row,year)
    def fetch(text):
        row,year=labels[normalize(text)]
        path=row['url'].removeprefix(BASE)
        if not re.fullmatch('official/groups/[a-z0-9]+[.]json',path):raise ValueError('非本站目錄。')
        r=read(path)[year]
        if normalize(full_name(r))!=normalize(text) or r['map']!=map_url([r]) or r['csv']!=BASE+'official/'+r['key']+'.csv':
            raise ValueError('網址與資料欄位不一致。')
        return r
    if normalize(label) in labels:
        first=fetch(label)
        refs=[first]
        if compare:
            if normalize(compare) not in labels:
                return dict(action='stop',reason='無法完整配對，請核對比較對象。')
            b=fetch(compare)
            if not valid_pair(first,b):
                return dict(action='stop',reason='僅接受清單內同指標跨年相減或同年同尺度跨指標並列。')
            refs.append(b)
        return dict(action='snapshot',map=map_url(refs),evidence=refs,
                    note='僅選出已存節錄，未即時查證原表。不同指標只並列共同地區。')
    if compare:return dict(action='stop',reason='沒有完整配對，不能只取其中一項。')
    slug=read('studio/zh.json').get(label)
    if slug:
        m=read('studio/maps.json')[slug]
        return dict(action='builtin',record=m,note='先讀來源與限制再判斷是否符合需求。')
    if not re.search(r'(?<!\d)(19|20)\d{2}(?!\d)',label):
        return dict(action='clarify',ask='請確認地區、年份、期間定義、指標及單位。')
    if re.search('降水量|雨量',label) and not re.search('實測|單年|長期|多年|當年',label):
        return dict(action='clarify',ask='請確認要單年實測或多年平均，並註明範圍。')
    result=dict(action='verify_external',guide=BASE+'official/',upload=finder['upload'],
                note='以下只供找原表。先查授權、期間、地區、單位、分母及數值。未確認前不可製圖。')
    terms=topic.replace('台','臺').split() or [word for word in ('降水','人口','所得','犯罪','農業','森林','氣溫','雨量','能源','土地','產量','種植','高齡','用電') if word in label][:2]
    if terms:
        cards=read('studio/catalog.json')
        matches=[r for r in cards.values() if all(t in r['title']+' '+r['topic'] for t in terms)]
        result.update(count=len(matches),candidates=[{k:r[k] for k in ['id','title','period','sources']} for r in matches[:5]])
    return result

def valid_pair(a,b):
    if a['scope']!=b['scope']:return False
    if a['series']==b['series']:
        return b['key'] in a['same_indicator'] and a['year']>b['year'] and all(a[k]==b[k] for k in ('title','unit','kind','agency','source'))
    return b['key'] in a['same_year'] and a['year']==b['year']

def verify(result):
    """Only retrieve pre-reviewed upstream endpoints defined in convert.py."""
    if result['action']!='snapshot':
        raise ValueError('請先選到可查核的官方節錄。')
    if __package__:
        from . import convert
    else:
        import convert
    refs=result['evidence']
    if len(refs) not in (1,2) or result['map']!=map_url(refs) or (len(refs)==2 and not valid_pair(*refs)):
        raise ValueError('地圖與證據不符。')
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
