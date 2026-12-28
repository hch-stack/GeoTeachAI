"""Independent CSV, JSON, coordinates, distances and rectangular sample audit."""
import json,csv,sys,math
from pathlib import Path
from verify_noaa import load_grid

def check(grid):
    catalog=json.loads(Path('index.json').read_text())
    titles=set()
    profiles=set()
    total=0
    for meta in catalog:
        card=json.loads((Path('..')/meta['json']).read_text())
        assert all(card[k]==v for k,v in meta.items())
        with open(Path('..')/meta['csv'],encoding='utf-8-sig') as f:
            fields,*records=csv.reader(f)
        rows=[list(map(float,row)) for row in records]
        assert fields==card['fields'] and rows==card['rows']
        assert len(rows)==card['count'] and len(rows)>=12
        assert card['title'] not in titles
        titles.add(card['title'])
        signature=tuple(tuple(row[:2]) for row in rows)
        assert signature not in profiles
        profiles.add(signature)
        w,s,e,n=card['bbox']
        startx,starty=rows[0][:2]
        dx,dy=(.25,0) if card['axis']=='lat' else (0,.25)
        for i,(x,y,km,z) in enumerate(rows):
            assert (x,y)==(startx+dx*i,starty+dy*i)
            assert w<x<e and s<y<n
            assert abs(km-40030.228884/360*((y-starty)+(x-startx)*math.cos(math.radians(y))))<.00051
            assert z==grid[int(4*(y+90))*1440+int(4*(x+180))]
        band=[grid[y*1440+x] for y in range(int((s+90)*4),int((n+90)*4))
              for x in range(int((w+180)*4),int((e+180)*4))]
        assert len(band)==len(rows)*5
        for key,values in [('profile',[r[3] for r in rows]),('band',band)]:
            st=card['stats'][key]
            assert st['n']==len(values)
            assert st['min_m']==min(values) and st['max_m']==max(values)
            assert st['range_m']==max(values)-min(values)
            assert math.isclose(st['mean_m'],sum(values)/len(values),abs_tol=.005001)
        if card['feature']=='海陸':
            assert min(r[3] for r in rows)<0<max(r[3] for r in rows)
        total+=len(rows)
    print(f'PASS {len(catalog)} unique profiles · {total} points · {5*total} band samples')

if __name__=='__main__':check(load_grid(*sys.argv[1:]))
