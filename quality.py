"""Offline validation for pull requests. No external credentials or API calls."""
import csv,json,re,math,subprocess
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

def public(url):
    parsed=urlsplit(url)
    if (parsed.scheme!='https' or not parsed.hostname or parsed.username is not None
        or any(k.lower() in {'key','token','access_token','api_key','apikey','sig','signature','password'} for k in parse_qs(parsed.query))):
        raise ValueError('需要不含登入資訊的公開 HTTPS 網址')

def check():
    # 臺灣地理教學用語。分級符號圖與數值分級另有用途。
    old_label = '分級' + '設色'
    result = subprocess.run(['git','grep','-IlF',old_label,'--','.'],capture_output=True,text=True)
    if result.returncode != 1:
        raise ValueError('請統一使用「分層設色圖」\n'+(result.stdout or result.stderr))
    cards=json.loads(Path('api/cards.json').read_text())
    for k,d in cards.items():
        assert d['id']==k and d['title'].strip() and d['links'],k
        for url in d['links']:public(url)
        assert 'participate.html?id='+k in Path('data/'+k+'.html').read_text(),k
    for p in Path('samples').glob('*.csv'):
        h,*rows=csv.reader(p.open(encoding='utf-8-sig'))
        assert h[-7:]==['資料卡','期間範圍','單位說明','限制說明','原始來源','權利條款','完整署名'],p
        assert rows and len({tuple(r) for r in rows})==len(rows),p
        for row in rows:
            assert len(row)==len(h) and all(v.strip() for v in row[-7:]),p
            assert set(row[-3].split())<=set(cards[p.stem]['links']),p
            for cell in row:
                if re.match(r'^\s*[=+@-]',cell):
                    assert math.isfinite(float(cell)),p
    for k,info in json.loads(Path('api/verified.json').read_text()).items():
        rows=json.loads(Path('api/'+k+'.json').read_text())
        assert len({(r[1],r[2]) for r in rows})==len(rows),k
        assert len(rows)*len(info['codes'])==info['checks'],k
        for row in rows:
            assert all(math.isfinite(float(row[3+j])) for j in range(len(info['codes']))),k
    syllabus=json.loads(Path('api/curriculum.json').read_text())
    public(syllabus['source'])
    library=json.loads(Path('shelf/cards.json').read_text())
    for item in syllabus['items']:
        selection=item['selection']
        assert set(selection['ids'])<=library.keys()
        assert not selection['primary'] or selection['primary']==selection['resources'][0]['id']
        assert item['content'].strip() and item['stage'] and item['page']>0
        assert item['ids']==[d['id'] for d in item['cards']]
        for d in item['cards']:
            assert d['sources']==cards[d['id']]['links']
    files=subprocess.check_output(['git','ls-files','-z']).decode().split('\0')
    size=sum(Path(f).stat().st_size for f in files if f)
    assert size<=900_000_000,size
    print(len(cards),'cards',size,'bytes')
if __name__=='__main__':check()
