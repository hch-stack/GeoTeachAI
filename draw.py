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
    files=fetch(f'lite/files-{bucket}.json',['e46162047de9cd798cfe0ece0c6f72d94383876adc67b75a26f06a8bc625df3c', '48e28d20627329202507829568dfa3bba2355269c1ca1fe2937c13655d19349f', '99cbbcc08df23cd35ee60d869d7199239eca50c47bd74d92215910c0dc341fb1', '8472ba1118bef7bb425fa117bc8bfdba67c3bf89916257cacfee2890cb0f3de2', '14c1ec5f9856a71af23a7653430e714b6c3a91ea9cfd9a0f41034b9e1ae66bd4', '50ce3cc85fafab4c252f6bd5c0b58226f5128ceb41fdbbe113e65c3ce7ec33c7', '430b4431607df72a5656d5dc86ff9184c38d91de2b742a900db844c473662e1f', '94d37c29fd14b044ba924184b610fb12c4ea9efdae77fcbf11577391e23032f5', '124cb7ef38781360f3458e64778720c5f97a8913fa079886a6cce0643acc6fa8', '1c145463da8cfccc70b9b97848ec8c27b3c15ab4e1f2317077aee7e753e4d9d7', 'a05ae4e05ca6a3ce975d96ea07c104bf571865767d2b6c120ce539879ac18307', '850997ecb036eb5fc47c55042a1beb1abc776fff3084ad338e64b65643960f14', 'a03f6e4b9302b180cf4bb7b51378e0ac238d6cf7e103842b8f01d5978520a170', 'de9a337788ef417ab177013166905298efebb97ec1406b87d13b4b0a2c3762e7', 'f5dfc715116ee61d81941d07e641e151a8b7bdf15ff1251dd0e1c9a7a4236b31', 'c023260f3f624f2b661c6f5a4f0ab89802b8754671aaea2b93c4398982656b39'][bucket])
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
