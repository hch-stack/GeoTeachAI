"""Reviewed teaching relationships; preserve official wording separately."""
from workshop.publish import read,root
from workshop.edition import base,edition
from html import escape
import json

def matches(rows):
    by_code={r['code']:r for r in rows}
    maps=read('regions')|read('nature')
    banks=read('banks')|read('practice')
    data=read('alignment')
    results={}
    for kind,source in [('blank',maps),('exam',banks)]:
        assert data[kind].keys()==source.keys()
        for k,refs in data[kind].items():
            assert refs and len({code for code,_ in refs})==len(refs)
            for code,note in refs:
                row=by_code[code]
                grade=5 if 'Ⅲ' in code else 7 if 'Ⅳ' in code else 10
                if kind=='exam':
                    assert any(grade in c['grades'] and k in c['topics'] for c in read('courses'))
                    path=f'exam.html?grade={grade}&topics={k}:1&total=1&pair=1'
                else:
                    path=f'blank.html?region={k}&mode=blank'
                    if k=='world':path+='&layers=coast,borders,equator,grid'
                results.setdefault(code,[]).append(dict(kind=kind,key=k,title=source[k]['title'],note=note,url=base+path,stage=row['stage'],content=row['content']))
    return results

def publish(rows):
    result=matches(rows)
    (root/'lessons-v6.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
    for path,text in edition().items():(root/path).write_text(text)
    return result

def panel(matches):
    def item(m):
        action='空白圖' if m['kind']=='blank' else '組卷'
        return f'<p><a href="{escape(m["url"])}">{action} · {escape(m["title"])}</a>　{escape(m["note"])}</p>'
    return '<details class="map-exercises"><summary>空白圖與填圖練習（'+str(len(matches))+'）</summary>組卷預設學段起始年級，每卷一題，可改年級及題數。'+''.join(map(item,matches))+'</details>'
