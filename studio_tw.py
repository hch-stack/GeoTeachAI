"""Annual Taiwan county teaching statistics. See studio-tw/README.md for series definitions."""
INCOME = '依綜合所得稅申報統計，納稅單位不等於一般家庭。未含政府移轉支出、免稅及分離課稅所得等，不能當作人均所得或家庭可支配所得。'
SERIES = {
    'TWCR': (103351, '刑案發生率（按機關別）', '件／十萬人口',
             '警方受理統計按機關別列示，非犯罪人口比例或居民受害機率。報案及統計方式影響數值，不宜直接評斷治安或跨年趨勢。'),
    'TWDR': (14229, '年底扶養比', '人／百名工作年齡人口',
             '每百名 15 至 64 歲人口對應的未滿 15 歲及 65 歲以上人口，不等同實際就業或扶養人數。'),
    'TWAI': (14229, '年底老化指數', '人／百名幼年人口',
             '每百名未滿 15 歲人口對應的 65 歲以上人口，可超過 100，不能當成高齡人口比例。'),
    'TWIG': (17963, '綜所稅申報每戶平均總所得', '千元／納稅單位', INCOME),
    'TWIT': (18114, '綜所稅申報每戶平均稅後所得', '千元／納稅單位', INCOME),
}

def configurations():
    cards={}
    for prefix,(dataset,label,unit,limit) in SERIES.items():
        tax=dataset in (17963,18114)
        owner='財政部財政資訊中心' if tax else '內政部統計處'
        for y in (range(2021,2024) if tax else range(2022,2026)):
            card=prefix+str(y)
            cards[card]=[dict(title=f'{y} 年臺灣縣市{label}', year=str(y), area='臺灣縣市',
                              unit=unit,kind='shade',limit=limit,layers=['rivers','latitude'],
                              credit=f'{owner} · {dataset} · {y} 年 · 政府資料開放授權條款第 1 版 · GeoTeachAI 節錄',
                              source='https://data.gov.tw/dataset/'+str(dataset))]
    return cards
