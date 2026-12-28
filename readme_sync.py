"""Rebuild README counts and validate local, Pages and statistical map links."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, parse_qs, unquote

def load(name):
    return json.loads(Path(name).read_text(encoding='utf-8'))

def publish():
    maps=load('api/stat-all.json')
    items=load('api/curriculum.json')['items']
    counts=[len(load('index.json')['topics']),len(load('api/cards.json')),
            len(load('api/tables.json')['tables']),len(items),
            sum(i['status']=='有試算表' for i in items),len(maps)]
    for file,labels in [
        ('README.md',['主題','資料卡','CSV 統計表','課綱學習內容','其中附試算表','統計地圖設定']),
        ('README_EN.md',['Topics','Cards','CSV tables','Curriculum items','With tables','Map settings'])]:
        path=Path(file)
        original=path.read_text(encoding='utf-8')
        start,end='<!-- counts -->','<!-- /counts -->'
        assert original.count(start)==original.count(end)==1
        block='\n'.join([start,'| '+' | '.join(labels)+' |','|'+ '---:|'*len(labels),
                          '| '+' | '.join(f'{n:,}' for n in counts)+' |',end])
        result=original.split(start)[0]+block+original.split(end)[1]
        if result!=original:
            path.write_text(result,encoding='utf-8')
    for file in ['README.md','README_EN.md','docs/access.md']:
        path=Path(file)
        for link in re.findall(r'\]\(([^)]+)\)|<img src="([^"]+)"',path.read_text(encoding='utf-8')):
            url=urlsplit(link[0] or link[1])
            if url.hostname=='hch-stack.github.io':
                target=Path(unquote(url.path).removeprefix('/GeoTeachAI/') or 'index.html')
                if target.name=='stats.html' and url.query:
                    assert parse_qs(url.query)['map'][0] in maps,url
            elif url.scheme:
                continue
            else:
                target=path.parent/unquote(url.path)
            assert target.is_file(),(file,target)

if __name__=='__main__':
    publish()
