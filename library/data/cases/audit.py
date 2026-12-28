"""Validate archived tables offline. Pass the directory of pinned inputs for upstream checks."""
import json,csv,sys,math,zipfile,io,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
read=lambda file:json.loads((root/file).read_bytes())
def audit(folder=None):
    data={}
    for card in read('index.json'):
        d=read('../'+card['json'])
        assert all(d[k]==v for k,v in card.items())
        with (root/'..'/card['csv']).open(encoding='utf-8-sig',newline='') as f:
            h,*rows=csv.reader(f)
        assert h[:-4]==d['labels'] and len(h)==len(d['fields'])+4
        assert len(rows)==len(d['rows'])==card['count']
        assert rows==[[*map(str,r),card['period'],card['source'],card['license'],card['limit']] for r in d['rows']]
        data[d['id'][5:]]=d['rows']
    assert len(data)==6
    assert all(a==b+c for _,a,b,c in data['HERD'])
    assert all(total==sum(categories) for _,_,total,*categories in data['FAITH'])
    assert sum(r[2] for r in data['GLACIER'])==706744
    assert sum(r[3] for r in data['GLACIER'])==274531
    assert abs(sum(r[3] for r in data['PERIOD'])-2500)<1e-8
    for uid,_,_,n,lo,hi,diff in data['RELIEF']:
        with (root/'../../spatial/nature'/(uid+'.csv')).open(encoding='utf-8-sig') as f:
            t=list(csv.reader(f))
        z=[int(row[3]) for row in t[1:]]
        assert (len(z),min(z),max(z),max(z)-min(z))==(n,lo,hi,diff)
    if folder:
        files={int(i):(folder/i).read_bytes() for i in read('pins.json')}
        for i,b in files.items():assert hashlib.sha256(b).hexdigest()==read('pins.json')[str(i)]
        def dist(p,q):
            a,b=map(math.radians,p);u,v=map(math.radians,q)
            return 6371.0088*math.acos(min(1,math.sin(b)*math.sin(v)+math.cos(b)*math.cos(v)*math.cos(a-u)))
        for f,r in zip(json.loads(files[2])['features'],data['RIVER'],strict=True):
            pts=f['geometry']['coordinates']
            assert abs(sum(dist(x,y) for x,y in zip(pts,pts[1:]))-r[2])<0.000051
            assert abs(dist(pts[0],pts[-1])-r[3])<0.000051
        eras={r['name']:r for r in json.loads(files[7])['success']['data'] if r['int_type']=='period'}
        for k,old,new,duration in data['PERIOD']:
            assert eras[k]['t_age']==new and eras[k]['b_age']==old and abs(old-new-duration)<1e-8
        glacier=list(csv.DictReader(files[10].decode().splitlines()))
        for r,a in zip(data['GLACIER'],glacier):
            assert r==[a['Region'],a['Full name'],int(a['Area RGI 7.0']),int(a['Count RGI 7.0'])]
        for k,total,_,diff in data['HERD']:
            rows=[r for r in json.loads(files[11]) if r['欄位名稱']==k]
            assert sum(int(r['數值']) for r in rows)==2*total-diff
            assert total==int(next(r['數值'] for r in rows if r['地區']=='臺中市'))
        with zipfile.ZipFile(io.BytesIO(files[15])) as z:
            for d,r in zip(csv.DictReader(z.read('census2021-ts030-rgn.csv').decode().splitlines()),data['FAITH'],strict=True):
                assert [*map(int,list(d.values())[3:])]==r[2:] and d['geography code']==r[0]
    print('PASS',sum(map(len,data.values())),'rows')
if __name__=='__main__':audit(Path(sys.argv[1]) if len(sys.argv)>1 else None)
