"""Materialize within-county extrema from the same snapshots used by core.js."""
from collections import defaultdict
from math import isfinite
from teaching_guide import SITE, load
from routes41 import LABELS

NOTES={
    'age65':'年底 65 歲以上戶籍人數。比較老化程度另查高齡占比。',
    'age0_14':'年底 0 至 14 歲戶籍人數。',
    'age15_64':'年底 15 至 64 歲戶籍人數，不代表實際就業人數。',
    'population':'年底戶籍人口，不代表實住人口。',
    'senior_pct':'年底 65 歲以上戶籍人口除以同年底戶籍人口，乘以 100。',
    'dependency_ratio':'年底每百名 15 至 64 歲戶籍人口對應的 0 至 14 歲與 65 歲以上人數。',
    'births':'出生登記按登記年計。計算粗出生率還需同口徑年中人口，不可用人數代替出生率。',
    'deaths':'死亡登記按登記年計，發生年可能不同，不能直接當作死亡率。',
    'natural_change':'出生登記減死亡登記，以全年登記數計算。',
    'net_moves':'全年戶籍遷入減遷出，含初設戶籍。負數中較接近零者數值較高。',
    'move_in':'全年戶籍遷入，含初設戶籍，可能重複登記。',
    'move_out':'全年戶籍遷出，可能重複登記。'
}
def metrics(years,counties,page,section,link):
    for year in years:
        for group,folder in [('AGE','ages'),('TWA','annual')]:
            key=group+year
            info=load('shelf/item/'+key+'.json')
            rows=load('library/data/'+folder+'/'+key+'.json')
            assert len({r['code'] for r in rows})==len(rows)==368
            regions=defaultdict(list)
            for row in rows:
                assert str(row['period'])==year
                regions[row['name'][:3]].append(row)
            assert set(regions)==set(counties)
            for metric,url in info['settings']['plots'].items():
                assert all(isfinite(r[metric]) for r in rows)
                unit='%' if metric=='senior_pct' else ' 人'
                src=info['sources']
                if group=='TWA':
                    move=metric in ('net_moves','move_in','move_out')
                    src=[s for s in src if s.endswith('/77144')==move]
                assert src
                origin=[link(s,'戶政司原表 '+s.split('/')[-1]) for s in src]
                origin.extend([link(info['csv'],'下載全臺 CSV'),link(url,'全臺製圖'),
                               link(SITE+'shelf/local-'+year+'.html','換指標')])
                parts=[section('資料來源與製圖',origin)]
                for county in counties:
                    local=regions[county]
                    values=[r[metric] for r in local]
                    def extremes(number):
                        names='、'.join(r['name'][3:] for r in local if r[metric]==number)
                        return names+' '+format(number,',')+unit
                    summary=('各區相同 '+extremes(min(values)) if min(values)==max(values)
                             else '最高 '+extremes(max(values))+'　最低 '+extremes(min(values)))
                    parts.append(section(county+'｜'+summary,[
                        link(SITE+f'explore/{year}-{county}.html','全部 '+str(len(local))+' 區明細'),
                        link(url+'&county='+county,'只畫'+county)]))
                lead=NOTES[metric]+' 各縣市內分別比較鄉鎮市區，按公開表列精度並列。'+info['quality']['proof']['scope']
                page('range-'+year+'-'+metric,year+' 年各縣市內鄉鎮市區'+LABELS[metric],lead,parts)
