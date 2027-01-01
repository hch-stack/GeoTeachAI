"""Cross-references for teaching with the crop survey and World Development Indicators."""
SITE = 'https://hch-stack.github.io/GeoTeachAI/'
AFA = 'https://agr.afa.gov.tw/afa/'
WDI = 'https://api.worldbank.org/v2/country/'
CROPS = {
    '001': '硬質玉米', '002': '食用玉米', '102': '落花生', '201': '甘藷',
    '305': '茶葉（茶）', '419': '甘藍', '601': '香蕉', '602': '鳳梨',
    '620': '本地種芒果', '621': '改良種芒果', 'RICE': '稻米（六類稻作）',
}


def _link(title, url, note):
    return dict(title=title, url=url, note=note)


def _survey(code, year=2025):
    # The rice form uses an empty item for the whole year and separates varieties.
    if code == 'RICE':
        return _link('農糧署 2025 稉稻縣市原表',
                     AFA + 'pgricecity.jsp?accountingyear=114&item=&crop=C01&city=00',
                     '稉稻是六類稻作之一。分別核對稻穀與糙米總產量，單位為公斤。')
    area = '結實面積' if code in ('601', '602', '620', '621') else '收穫面積'
    return _link(f'農糧署 {year} {CROPS[code]}縣市原表',
                 AFA + f'pgcropcity.jsp?accountingyear={year - 1911}&item=03&crop={code}&city=00',
                 f'全年作。種植面積與{area}分欄列出，單位為公頃。比較總產量請看收量（公斤）。')


def _crop_map(code, scale, metric):
    label, region = {'C': ('縣市', 'county'), 'T': ('鄉鎮市區', 'town')}[scale]
    if metric == 'area':
        field = '實際種植面積' if code == 'RICE' else '種植面積'
        note = '單位為公頃。全年可能重複計作，不能據此推算農地占比。'
    else:
        field = '稻穀總產量' if code == 'RICE' else '收量'
        note = '單位為公斤。未列地區保留缺值，縣市與鄉鎮數值不可重複加總。'
    return _link(f'2025 {CROPS[code]}各{label}{field}圖',
                 SITE + f'stats.html?map=FARM{code}{scale}-2025-{metric}-symbol-{region}', note)


def _agriculture():
    result = {}
    for code in CROPS:
        if code == '102':  # The official survey covers more crops than the map catalog.
            continue
        for scale in ('C', 'T'):
            other = 'T' if scale == 'C' else 'C'
            items = [_survey(code), _crop_map(code, scale, 'area'), _crop_map(code, scale, 'yield')]
            if scale == 'C' and code in ('305', '601', '602'):
                items.append(_survey(code, 2024))
            else:
                items.append(_crop_map(code, other, 'yield'))
            result[f'FARM{code}{scale}'] = items

    download = _link('下載農糧署 2025 落花生縣市表（XLS）',
                     _survey('102')['url'] + '&isPrint=Y',
                     '檔案內為 HTML 表格。依縣市比較全年收量，合計列須另計。')
    result['AG200'] = [_survey(c) for c in ('601', '602', '305', '102')]
    result['AG301'] = [_survey('102'), download, _survey('601'), _survey('305')]
    result['AG304'] = [_survey(c, y) for c in ('602', '601') for y in (2024, 2025)]
    result['AG410'] = [download, _survey('602'), _survey('305'), _survey('601')]
    result['AG411'] = [_survey('102'), _survey('305'), _survey('601')]
    result['AG300'] = [_crop_map(c, 'T', 'yield') for c in ('601', '602', '305', '419')]
    for key, scale in [('AG311', 'T'), ('AG312', 'C')]:
        result[key] = [_survey('RICE'), _crop_map('RICE', scale, 'yield'), _crop_map('RICE', scale, 'area')]
    return result


def _world():
    result = {}

    def group(keys, *items):
        for key in keys.split():
            result[key] = list(items)

    def chart(title, key, plot, note):
        return _link(title, SITE + f'core.html?id={key}&plot={plot}', note)

    def table(title, indicator, note):
        return _link(title, SITE + f'tables/WB-{indicator}.html', note)

    def series(title, countries, indicator, note):
        return _link(title, WDI + f'{countries}/indicator/{indicator}?date=2010:2024&format=json', note)

    population = table('世界各經濟體年中人口表', 'SP.POP.TOTL',
                       '單位為人。早期年份間隔不一，比較前請核對年份與統計範圍。')
    density = chart('2024 世界人口密度圖', 'WB-EN.POP.DNST', '2024',
                    '以每平方公里陸地人口數比較，各經濟體的平均值無法呈現境內差異。')
    land = table('世界各經濟體陸地面積表', 'AG.LND.TOTL.K2',
                 '單位為平方公里。計算密度時請配對同一年中人口，分母扣除內陸水域。')
    comparison = series('世界銀行 2010–2024 印度與中國年中人口', 'IND;CHN', 'SP.POP.TOTL',
                        '逐年比對兩國估計值。記錄 lastupdated 版本，年中估計無法定位交叉日期。')
    lines = [chart(f'2010–2024 {name}年中人口趨勢', key, 'SP.POP.TOTL',
                   '世界銀行估計值，單位為人。比對普查數字時請核對基準日與涵蓋地區。')
             for key, name in [('REGIND', '印度'), ('REGCHN', '中國')]]
    group('WB-SP.POP.TOTL REGIND REGCHN C3804', comparison, *lines, density)
    group('WB-EN.POP.DNST WB-AG.LND.TOTL.K2 C04 C35', density, population, land, comparison)
    group('C03 C34 C68 WB-SP.POP.GROW', population, density,
          chart('2024 世界人口年成長率圖', 'WB-SP.POP.GROW', '2024', '單位為百分比。人口規模與成長速度須分開比較。'))
    group('C02 C33 C50 REGJPN WB-SP.POP.65UP.TO.ZS',
          chart('2024 世界高齡人口占比圖', 'WB-SP.POP.65UP.TO.ZS', '2024',
                '65 歲以上人口占總人口的百分比。計算老年扶養比時，分母改採 15 至 64 歲人口。'),
          chart('2010–2024 日本高齡人口占比趨勢', 'REGJPN', 'SP.POP.65UP.TO.ZS',
                '比較兩年占比的差距時使用百分點。'),
          series('世界銀行日本高齡人口占比原表', 'JPN', 'SP.POP.65UP.TO.ZS',
                 '2010–2024 年逐年資料。以 date 對應年份，保留缺值。'))
    group('C13 C25 C100 REGNGA WB-SP.URB.TOTL.IN.ZS',
          chart('2024 世界都市人口占比圖', 'WB-SP.URB.TOTL.IN.ZS', '2024',
                '都市人口占總人口的百分比。各經濟體的都市定義可能不同。'),
          table('世界各經濟體都市人口占比表', 'SP.URB.TOTL.IN.ZS',
                '依經濟體代碼與年份取值。比較都市人口年成長率須另查成長指標。'),
          chart('2010–2024 奈及利亞都市人口占比趨勢', 'REGNGA', 'SP.URB.TOTL.IN.ZS',
                '比較占比變化時使用百分點。'),
          series('世界銀行奈及利亞都市人口占比原表', 'NGA', 'SP.URB.TOTL.IN.ZS',
                 '2010–2024 年逐年資料。以 NGA 對應奈及利亞，保留缺值。'))
    group('C14 C26 C40 C69 D105 WB-NY.GDP.PCAP.CD WB-NY.GDP.PCAP.PP.CD WB-NY.GDP.PCAP.KD WB-NY.GDP.MKTP.CD',
          chart('2024 世界人均 GDP 圖', 'WB-NY.GDP.PCAP.CD', '2024',
                '每人當年美元，未調整物價或購買力差異。'),
          table('購買力平價人均 GDP 表', 'NY.GDP.PCAP.PP.CD',
                '單位為當年國際元。適合比較同年各地購買力。'),
          table('固定價格人均 GDP 表', 'NY.GDP.PCAP.KD',
                '以 2015 年美元計價，可比較同一經濟體跨年的實質變化。'),
          table('GDP 總額表', 'NY.GDP.MKTP.CD', '單位為當年美元。核算人均數值須再除以同年年中人口。'))
    return result


def links() -> dict:
    """Return independent recommendation records, with no network or build dependency."""
    return {key: [item.copy() for item in values]
            for key, values in {**_agriculture(), **_world()}.items()}
