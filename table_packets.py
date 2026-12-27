"""One lossless observation table per CSV, separate from filtered map inputs."""
import csv
from hashlib import sha256
from pathlib import Path


def publish(cards, tables, routes, site, dump):
    folder = Path('api/tables')
    folder.mkdir(exist_ok=True)
    catalog = []
    for key, rows in tables.items():
        card = cards[key]
        source = Path('samples', key+'.csv')
        with source.open(encoding='utf-8-sig') as stream:
            header, *records = csv.reader(stream)
        # No silently dropping row-specific source, licensing or credit.
        metadata, = {tuple(row[-7:]) for row in records}
        assert metadata[0] == key and list(metadata[1:4]) == [card[f] for f in ('period','unit','limit')]
        assert rows == [r[:-7] for r in records] and card['fields'] == header[:-7]
        choices = [r for r in routes if r['params']['id']==key]
        assert choices and all(r['url'].startswith(site+'?id='+key+'&') for r in choices)
        item = dict(card=key,title=card['title'],topic=card['topic'],period=card['period'],
                    count=len(rows),packet=site+str(folder/(key+'.json')))
        packet = dict(**item,ready=card['ready'],access='snapshot',csv=card['csv'],sha256=sha256(source.read_bytes()).hexdigest(),
                      source=metadata[4].split(),terms=metadata[5],credit=metadata[6],
                      unit=card['unit'],limit=card['limit'],fields=card['fields'],rows=rows,
                      charts=card['charts'],routes=[dict(title=r['title'],params=r['params'],url=r['url']) for r in choices])
        dump(folder/(key+'.json'),packet)
        catalog.append(item)
    dump('api/tables.json',dict(ready=site+'api/ready.json',guide='選一筆 packet，先核對 fields、count、rows、period、unit、limit。完整表可能包含多個年份或地區。核對 routes 的 params，只提供符合問題的 url。原始來源未另讀時註明使用本站快照。地圖另查 maps。',maps=site+'api/maps.json',tables=catalog))
