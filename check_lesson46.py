"""Recheck the seven classroom CSV excerpts from preserved originals.

Place the eight original responses listed under inputs in lessons/extracts.json
in one folder, then run python check_lesson46.py FOLDER. Filenames are ignored.
A refreshed source must be reviewed separately if its digest has changed.
"""
import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def table(raw, encoding='utf-8-sig'):
    return list(csv.reader(StringIO(raw.decode(encoding))))


def excerpt(key, blobs):
    first = blobs[0]
    if key=='toilets':
        fields=('站代號','站名','地址','提供服務時段')
        return [[x.findtext(k) for k in fields] for x in ET.fromstring(first).findall('Table')
                if x.findtext('站代號') in ('D2041','D2042')]
    if key=='sidewalks':
        return table(first,'cp950')[1:]
    if key=='schools':
        fields=('Seq','學校名稱','行政區')
        return [[str(r[k]) for k in fields] for r in json.loads(first)['data'] if r['Seq'] in (1,2,3,8)]
    if key=='river':
        return [[v.replace('\n','') for v in r[:4]] for r in table(first)[1:]]
    if key=='sewage':
        def series(raw, column):
            rows=table(raw)
            index=rows[0].index(column)
            return {r[0]:r[index] for r in rows[1:] if r}
        total=series(first,'年底累計接管戶數/總計[戶]')
        removed=series(blobs[1],'污水處理生化需氧量BOD去除量數值[公噸]')
        return [[y,total[y+'年底'],removed[y+'年']] for y in ('112','113','114')]
    if key=='post':
        return [[r[i].strip() for i in (0,1,3,7)] for r in table(first)[1:5]]
    if key=='heritage':
        fields=('id_no','name_en','category','date_inscribed')
        subset=[[r[k] for k in fields] for r in json.loads(first)
                if r['id_no'] in ('20','148','314','948','1223')]
        return sorted(subset,key=lambda r:r[-1])
    raise ValueError(key)


def verify(folder):
    files={sha256(f.read_bytes()).hexdigest():f for f in folder.iterdir() if f.is_file()}
    total=0
    for path,meta in json.loads(Path('lessons/extracts.json').read_bytes()).items():
        sources=[]
        for item in meta['inputs']:
            if item['sha256'] not in files:
                raise ValueError('找不到相同版本的原表，請核對檔案及版本。'+item['source'])
            sources.append(files[item['sha256']].read_bytes())
        output=Path(path).read_bytes()
        if sha256(output).hexdigest()!=meta['sha256']:
            raise ValueError('節錄檔案已變更。'+path)
        values=[r[:-5] for r in table(output)[1:]]
        if values!=excerpt(Path(path).stem,sources):
            raise ValueError('原表與課綱節錄不符。'+path)
        print(path,len(values))
        total+=len(values)
    return total


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print('核對筆數',verify(parser.parse_args().folder))
