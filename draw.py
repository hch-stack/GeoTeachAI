"""GeoTeachAI. Save this file beside the reviewed chart.py. Python 3.9+."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

BASE='https://hch-stack.github.io/GeoTeachAI/'


def verify(data,digest):
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('版本不同或內容不完整，請更新 draw.py 和 chart.py。')
    return data


def fetch(path,digest):
    with urlopen(BASE+path,timeout=30) as response:
        return json.loads(verify(response.read(),digest))


def draw(key,number=None):
    if not __debug__:raise ValueError('請用一般模式執行。')
    bucket=hashlib.sha256(key.encode()).digest()[0]%16
    files=fetch(f'lite/files-{bucket}.json',['d5cceb983316917bd7485ce3827cb8fa7b6821f93dd4ca7a75e908e4ef77fd5a', '01edc3d7bb7de2025e75403ad255c0cdac25ac63c0eef4bc5ad946594eca10d3', '5e7021bbf92b5173fa7700065c2e9c7c765cc37e3eae325c416f7739bdd3e6c4', 'a0d41cd187b4fe1a9b46c8719ce6fa3acfa0f373af155779e9a2865fc87c5fb3', '2f8854159e7cec5a08dafa5f20426df5b6c7f6f58058254afdd77d2cffac6c35', 'e03da32ab5f66b2ca937c838f56f38f3874138714238fc0a071ba5594a640c83', '6a123eda656993140435a29b41abd1545ef668cdc64dee33fe8aded424a4a10a', '8d18040c18583f52b92cc7e254d6c9491a5f0a6a40ad3fb1788f1528044d2d72', '96d0a8c2aa38feeb150a875df0ddf5b7131a88e6eee5f66e85fc6e243548b269', 'f60cb55f2b72059ceb2dbc17ba44cb2164a78407d0c46c0db52408a6f07237d4', 'e7c9dc4c7000936d9cf7d9b90ed977c0eb46774425040c9f3e0687794919eb43', '3bfa825c9e7ee59e267e8e10bc85ccda428e5c7d2b1fd0b28637ff75dcd907d2', '44c7aac48e3d148e98a82582fc5fe924dccd96043dafc3c58106d38cd83a52c3', '338f46e498d8c9d3ebef376801a8558d0ecf4e0a9ce3095aaefdbcfb5642d8fe', '83a53748d785188f9abf7ca8e73d85d35688b8ab1c6129d0e16cdef90ac23b79', '5b12f546adae96e2233b396618bcdd7c0c120099da1792f625a2ed27fc44051f'][bucket])
    if 'api/'+key+'-links.json' not in files:raise ValueError('查無卡號。')
    def get(path):return fetch(path,files[path])
    routes=get('api/'+key+'-links.json')
    if number is None:
        for i,r in enumerate(routes,1):print(i,r['title'],r['url'])
        return
    if not 1<=number<=len(routes):raise ValueError('沒有此圖號。')
    r=routes[number-1]
    print(r['url'])
    verify(Path(__file__).with_name('chart.py').read_bytes(),files['chart.py'])
    import chart
    if key=='R3901':
        for url in get('api/ready/R3901.json')['source']:
            try:
                with urlopen(url,timeout=18) as response:
                    svg,note,*_=json.loads(chart.render(r,response.read().decode(),{}))
                print(r['credit'],note,url)
                return svg
            except (OSError,ValueError,KeyError,IndexError,TypeError,AssertionError):
                continue
        raise ValueError('無法確認普查資料版本，停止製圖。')
    geo=r['geo']
    shapes=get('districts.json' if geo=='districts' else 'geo/'+geo+'.json') if geo else {}
    svg,note,*_=json.loads(chart.render(r,'',shapes,get('api/'+key+'.json')))
    print(r['credit'],note,BASE+'lite/'+key+'.txt',sep='\n')
    return svg


if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('python draw.py C49 1')
    args=sys.argv[1:]
    drawing=draw(args[0],int(args[1]) if len(args)==2 else None)
    if drawing:Path(args[0]+'-'+str(int(args[1]))+'.svg').write_text(drawing,encoding='utf-8')
