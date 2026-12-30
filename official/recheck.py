"""Download each distinct pinned upstream once and verify every derived series."""
import argparse,csv,io,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
if __package__:from . import convert
else:import convert

def check(cache=None):
    root=Path(__file__).resolve().parent
    sources=json.loads((root/'sources.json').read_text())
    if set(sources)!=set(convert.SAMPLES):raise ValueError('原表清單不一致')
    groups={}
    for k,r in sources.items():
        if r['download']!=convert.SAMPLES[k][0]:raise ValueError(k)
        groups.setdefault(r['download'],[]).append(k)
    def group(keys):
        key=keys[0]
        file=cache/key if cache else None
        cached=file and file.is_file()
        raw=file.read_bytes() if cached else convert.download(key)
        digest=hashlib.sha256(raw).hexdigest()
        for k in keys:
            ref=sources[k]
            data=convert.official(k,raw)
            stream=io.StringIO(newline='')
            csv.writer(stream,lineterminator='\n').writerows([convert.HEAD,*data])
            if stream.getvalue().encode('utf-8-sig')!=(root/(k+'.csv')).read_bytes():raise ValueError(k+' 欄位或值變動')
            if len(data)!=ref['rows']:raise ValueError(k+' 筆數變動')
        return dict(keys=keys,mode='cache' if cached else 'live',raw_changed=digest!=sources[key]['raw_sha256'],rows=sum(sources[k]['rows'] for k in keys),sha256=digest)
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(group,groups.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,help='選填。使用本機已下載的原表，缺檔才下載。')
    print(json.dumps(check(p.parse_args().cache),ensure_ascii=False,indent=2))
