"""Connect actual learning content to pre-rendered maps. Never infer coverage from a keyword."""
from pathlib import Path
import json
from urllib.parse import quote

SUGGESTIONS={
    'Ab-Ⅱ-1':['tw-county','tw-town'],
    'Ab-Ⅲ-1':['tw-county','tw-town'],
    'Ac-Ⅲ-3':['tw-county','tw-town'],
    '地Aa-Ⅳ-1':['world','sea','tw-county'],
    '地Aa-Ⅳ-3':['tw-county','tw-town'],
    '地Ab-Ⅳ-1':['yushan'],
    '地Ab-Ⅳ-2':['tw_ranges','yushan'],
    '地Af-Ⅳ-3':['tw-county','tw-town'],
    '地Ba-Ⅳ-1':['east','CHN'],
    '地Bc-Ⅳ-1':['world','oceania','AUS','NZL','ATA'],
    '地Bd-Ⅳ-1':['east','JPN','KOR','PRK'],
    '地Be-Ⅳ-1':['sea','south','VNM','THA','IDN','PHL','IND','PAK','BGD'],
    '地Bf-Ⅳ-1':['world','SAU','IRN','EGY','DZA'],
    '地Bg-Ⅳ-1':['africa','NGA','KEN','ZAF'],
    '地Bh-Ⅳ-1':['europe','RUS','DEU','FRA','GBR'],
    '地Bi-Ⅳ-1':['na','sa','CAN','USA','MEX','BRA','ARG'],
    '地Ca-Ⅳ-2':['tw-town','tw-county'],
    '地Cb-Ⅴ-1':['east','CHN','JPN','KOR'],
    '地Cd-Ⅴ-1':['oceania','AUS','NZL'],
    '地Ce-Ⅴ-1':['world','SAU','EGY','IRN','IDN'],
    '地Cg-Ⅴ-1':['USA','na'],
    '地Ha-Ⅴ-2':['tw-town','tw-county'],
    '地Ac-Ⅴ-1':['world','tw-town'],
    '地Ac-Ⅴ-2':['tw-town','yushan'],
    '地Ac-Ⅴ-3':['yushan','tw-town'],
    '地Bb-Ⅴ-3':['yushan'],
    '地Eb-Ⅴ-4':['tw-town','world'],
}


def publish(rows,exercises,site):
    maps=json.loads(Path('outlines/index.json').read_text())['cards']
    courses={}
    for lesson in rows:
        code=lesson['code']
        keys=list(SUGGESTIONS.get(code,[]))
        for activity in exercises.get(code,[]):
            if activity['kind']!='blank':
                continue
            key=activity['key'].replace('town_','county-')
            if key=='countries':key='world'
            if key not in keys:keys.append(key)
        if keys:
            courses[code]=dict(stage=lesson['stage'],topic=lesson['topic'],content=lesson['content'],
                         maps=keys,url=site+'blank.html?course='+quote(code),
                         svg=[maps[key]['svg'] for key in keys])
    Path('outlines/courses.json').write_text(json.dumps(courses,ensure_ascii=False,separators=(',',':')))
    return courses
