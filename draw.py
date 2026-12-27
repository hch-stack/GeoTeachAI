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
    files=fetch(f'lite/files-{bucket}.json',['cf068199ce03c5c89ac417f4f5bda22ef580a3fffd8614907c13f77b80b8e575', '9cb0dbff2c6f4e356aac7a554c68b512a84778b0c129803668cb51667e72df1a', '063c1d2cd5c321c04a1dc5cd34216b5dc57c51ace12bf3f4e6190db8ac7a5e66', 'b2ebb2e6ac3579d49a3e3c7c0a1801324d2c9eb29557e15dbee06ad10b106fd5', '9be93f7267c0115ab23155222ff5aa3b9dd1f764cdfd2adac49541d3a735dbd6', '9795184120e49b860922b56e66c5aa5fba7e5de1ffcb6fefb00fe04f1599a053', '4c1b65fceb3836168441a874a8727a1c4c3b7de3aa07b16453934ec54b298e91', '28a9b243a618fbb9c42e42450d934cdca1ff76b5dede77cb3e06a116e0f479ed', '0b2cc85793b8630febf88d21400546a3be3b46cc175989b42c0df388dd7adc60', '2c2b5363c3aaf78e7934f34fa60b917ffcf239eeefcad68dee63dc2c1b2dbb6f', '179946833ab68b35dd3579058383e00c1bdc3bde57d3d5b2677c4c349bd6832f', '1185ddbe1b068367cd6d17e7bced9bdeda376576357b5d1f40f2a402b320f2b4', 'aff6303c8f789f0209b7b4313e77d4699909d9a1abb579dc0333862a690e9123', '56dfd597f71ec22e16d86c3c2220f8c09051451fe9d6b61b0e1f6902b5298144', '6fb016b9218d9d8da928c40487bfe7699a2d111c9f5ad35c36189afd8bba5963', 'e047b85b009c8d385d50b9a474091e90576b92ce0d23bcd2bae8f957d20052f8'][bucket])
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
