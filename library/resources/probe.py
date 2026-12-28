"""Check public data endpoints, not legal status. No files downloaded to disk."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import csv, json, struct, zlib
from xml.etree import ElementTree

def probe(r):
    n = int(r['id'][4:])
    assert all(r[k].startswith('https://') for k in ('url','source','terms'))
    for attempt in range(2):
        try:
            with urlopen(r['url'],timeout=30) as f:
                assert f.status == 200 and f.url.startswith('https://')
                b = f.read(1000000)
            break
        except OSError:
            if attempt:
                raise
            print(r['id'],'retry',flush=True)
    if n in (1,2,8,9):
        rows = json.loads(b)['features']
        if n in (1,2):
            assert rows[0]['geometry']['type'] in (('Polygon','MultiPolygon') if n==1 else ('LineString','MultiLineString'))
        elif n==8:
            assert {'PlateA','PlateB'} <= rows[0]['properties'].keys()
        else:
            assert {'Volcano_Number','Latitude','Longitude','Major_Rock_Type'} <= rows[0]['properties'].keys()
    elif n in (3,4):
        assert (b'HydroRIVERS' if n==3 else b'HydroBASINS') in b and b'.zip' in b
    elif n==5:
        assert all(key in b for key in (b'z.z[7][10]',b'z.lat[7]',b'z.lon[10]'))
    elif n in (6,7):
        item = json.loads(b)['success']
        assert item['license']=='CC-BY 4.0'
        assert {'t_age','b_age', 'lith' if n==6 else 'int_id'} <= item['data'][0].keys()
    elif n==10:
        rows = list(csv.DictReader(b.decode().splitlines()))
        assert 'Area RGI 7.0' in rows[0] and len(rows)>=19
    elif n in (11,12):
        rows = json.loads(b)
        names = {v['地區'] for v in rows if v['地區']!='臺中市'}
        assert len(names)==29 and len({v['行政區域代碼'] for v in rows})==1
        assert ('豬' if n==11 else '食品製造業') in {v['欄位名稱'] for v in rows}
    elif n==13:
        assert '產量-公斤' in b.decode('utf-8-sig').splitlines()[0]
    elif n==14:
        assert 'LUIMAP01' in {x.find('{*}Identifier').text for x in ElementTree.fromstring(b).findall('.//{*}Layer')}
    elif n in (15,16,17):
        assert b.startswith(b'PK\x03\x04') and struct.unpack_from('<H',b,8)[0]==8
        a,c = struct.unpack_from('<HH',b,26)
        first = zlib.decompressobj(-15).decompress(b[30+a+c:],32768)
        assert (b'Religion:',b'Main language',b'Ethnic group:')[n-15] in first.splitlines()[0]
    elif n==18:
        assert b'Glottocode' in b.splitlines()[0] and b'Latitude' in b.splitlines()[0]
    elif n==19:
        j=json.loads(b)
        assert j['title']=='Roma' and j['names'] and len(j['reprPoint'])==2 and '3.0' in j['rights']
    else:
        raise ValueError(n)
    return r['id']

if __name__=='__main__':
    records=json.loads(Path(__file__).with_name('index.json').read_text(encoding='utf8'))
    assert len({r['id'] for r in records})==len(records)==19
    with ThreadPoolExecutor(5) as pool:
        for item in pool.map(probe, records):
            print(item,'PASS',flush=True)
