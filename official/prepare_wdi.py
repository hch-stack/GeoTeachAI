"""Rebuild a WDI manifest for review without altering the live registry.
python official/prepare_wdi.py --cache /tmp/geo7raw --manifest /tmp/wdi7.json
Use a fresh cache for a new upstream release. Review changes before publishing.
"""
import argparse
import csv
import hashlib
import io
import json
import re
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import convert
else:
    import convert

# WDI's annual snapshots are estimates where indicated by the publisher.
# Deliberately omit AG.LND.PRCP.MM, a long-term mean, from annual comparisons.
SERIES = """
ER.H2O.INTR.K3 境內可再生淡水資源量 十億立方公尺 總量 FAO 境內形成的多年平均可再生水資源量，非該年實測降雨或用水量，不可比較年度變化。
ER.H2O.INTR.PC 人均境內可再生淡水資源量 立方公尺／人 強度 FAO 境內多年平均可再生淡水資源量除以人口，變化不代表當年降水量改變。
AG.LND.CREL.HA 穀物收穫面積 公頃 總量 FAO 多期作可重複計算，不代表實際土地覆蓋。
NY.GDP.MKTP.CD 國內生產毛額 當期美元 總量 各國統計機關等 按當年價格及匯率換算，跨年名目差額不等同實質成長。
NY.GDP.PCAP.CD 平均每人國內生產毛額 當期美元／人 強度 各國統計機關等 當期美元GDP除以年中人口，非個人所得或購買力平價。
IT.NET.USER.ZS 網際網路使用人口占比 % 百分比 國際電信聯合會 近三個月曾使用網際網路的人口占比，非家戶連線率。
NV.AGR.TOTL.ZS 農林漁業附加價值占GDP比率 % 百分比 各國統計機關等 包含林業與漁業，不代表農業就業人口比率。
NV.IND.TOTL.ZS 工業附加價值占GDP比率 % 百分比 各國統計機關等 工業包含營建業，不等於製造業。
NV.SRV.TOTL.ZS 服務業附加價值占GDP比率 % 百分比 各國統計機關等 各產業加總可能因稅及補貼等因素不等於百分之百。
SP.POP.TOTL 總人口 人 總量 聯合國等 年中居住人口估計，不以國籍或戶籍為限。
SP.POP.65UP.TO.ZS 65歲以上人口占比 % 百分比 聯合國 含65歲，分母為全體人口，非老化指數。
SP.POP.0014.TO.ZS 0至14歲人口占比 % 百分比 聯合國 年齡含首尾，分母為全體人口。
SP.POP.1564.TO.ZS 15至64歲人口占比 % 百分比 聯合國 年齡含首尾，不代表實際勞動參與。
SP.URB.TOTL.IN.ZS 都市人口占比 % 百分比 聯合國 各國都市定義有別，採聯合國整理估計。
SP.RUR.TOTL.ZS 鄉村人口占比 % 百分比 聯合國等 依各國都市定義推估，與都市人口占比互補，不能當作獨立查證。
SP.URB.TOTL 都市人口 人 總量 聯合國等 依世界銀行人口及聯合國都市比例估計，各國都市定義有別。
SP.RUR.TOTL 鄉村人口 人 總量 聯合國等 由總人口扣除都市人口估計，各國都市定義有別。
SP.DYN.LE00.IN 出生時平均餘命 歲 強度 聯合國等 假設出生當年各年齡死亡率不變，非實際死亡平均年齡。
SP.DYN.CBRT.IN 粗出生率 ‰ 強度 聯合國等 當年每千名年中人口的活產數，受年齡結構影響。
SP.DYN.CDRT.IN 粗死亡率 ‰ 強度 聯合國等 當年每千名年中人口的死亡數，未按年齡標準化。
SP.DYN.TFRT.IN 總生育率 人／婦女 強度 聯合國等 依當年各年齡生育率推估每位婦女一生生育子女數。
EN.POP.DNST 人口密度 人／平方公里 強度 FAO等 年中人口除以陸地面積，不能反映區內疏密差異。
AG.LND.AGRI.ZS 農業用地占陸地面積 % 百分比 FAO 包含可耕地、永久作物用地與永久牧草地。
AG.LND.CROP.ZS 永久作物用地占陸地面積 % 百分比 FAO 包含長期栽培且收穫後無須重種的作物，不含木材林。
AG.LND.AGRI.K2 農業用地面積 平方公里 總量 FAO 包含可耕地、永久作物用地與永久牧草地。
AG.LND.FRST.K2 森林面積 平方公里 總量 FAO 含天然林與人工林，不含農業生產樹木，與衛星樹冠覆蓋定義有別。
AG.LND.ARBL.HA.PC 每人可耕地面積 公頃／人 強度 FAO等 包括短期作物用地與暫時休耕地，非農戶平均持有面積。
AG.LND.ARBL.HA 可耕地面積 公頃 總量 FAO 複種地只計一次，包含暫時休耕地，不含永久作物用地。
AG.YLD.CREL.KG 穀物單位面積產量 公斤／公頃 強度 FAO 以穀物收穫面積為分母，排除收割作青飼料的作物。
AG.PRD.CREL.MT 穀物產量 公噸 總量 FAO 僅含收穫作乾穀粒的作物，不含青飼料。
AG.SRF.TOTL.K2 總面積 平方公里 總量 FAO 包含內陸水體及部分沿海水道，非純陸地面積。
AG.LND.TOTL.K2 陸地面積 平方公里 總量 FAO 不含內陸水體、大陸礁層主張及專屬經濟海域。
EG.ELC.ACCS.ZS 可取得電力的人口占比 % 百分比 世界銀行 可取得電力不表示供電不中斷或用電量高。
EN.GHG.ALL.PC.CE.AR5 人均溫室氣體排放量 公噸CO₂e／人 強度 JRC、IEA 排除土地利用、土地利用變遷與林業，採AR5二氧化碳當量，非氣溫觀測。
EN.GHG.CO2.PC.CE.AR5 人均二氧化碳排放量 公噸CO₂e／人 強度 JRC、IEA 排除土地利用、土地利用變遷與林業，僅含二氧化碳，勿與溫室氣體總量重複加計。
""".strip().splitlines()


def cached(path, url):
    if not path.exists():
        with urlopen(url, timeout=60) as r:
            if r.status != 200 or not r.geturl().startswith(url.split('/v2')[0].split('/metadataglossary')[0]+'/'):
                raise ValueError('Unverified source: '+url)
            raw = convert.read_bytes(r)
        path.write_bytes(raw)
    return path.read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(cache, output):
    result, observations, files = {}, {}, {}
    for line in SERIES:
        code, title, unit, kind, owner, limit = line.split()
        series = 'wdi'+code.lower().replace('.', '')
        source = 'https://data.worldbank.org/indicator/'+code
        terms = 'https://databank.worldbank.org/metadataglossary/world-development-indicators/series/'+code
        if code in ('NY.GDP.MKTP.CD','NY.GDP.PCAP.CD'):
            terms=source
        license_text = re.sub('<[^>]+>', ' ', cached(cache/(series+'lic'), terms).decode())
        if terms==source:
            if not re.search(re.escape('"'+code+'",')+r'.{0,20}"License_Type".{0,40}"CC BY-4.0"', license_text):
                raise ValueError('Check WDI indicator licence: '+code)
        elif not re.search(r'License Type\s+CC BY-4\.0\b', license_text):
            raise ValueError('Check licence: '+code)
        meta = json.loads(cached(cache/series, 'https://api.worldbank.org/v2/indicator/'+code+'?format=json'))[1]
        info, = [m for m in meta if m['id']==code and m['source']['id']=='2']
        agency = '世界銀行 WDI／'+owner
        for year in ('2018','2019','2020','2021','2022','2023'):
            if code.startswith('ER.H2O.') and year=='2023':continue
            if code=='ER.H2O.INTR.K3' and year!='2022':continue
            key = series+year
            url = f'https://api.worldbank.org/v2/country/all/indicator/{code}?date={year}&format=json&per_page=400'
            raw = cached(cache/key, url)
            header, table = json.loads(raw, parse_float=Decimal)
            if (header['sourceid'],header['page'],header['pages'],header['total']) != ('2',1,1,len(table)):
                raise ValueError('Unexpected dataset or pagination: '+key)
            if any(r['date']!=year or r['indicator']['id']!=code or r['indicator']['value']!=info['name'] for r in table):
                raise ValueError('Check period/definition: '+key)
            pairs = [(r['countryiso3code'],r['value']) for r in table if r['countryiso3code'] in convert.WORLD and r['value'] is not None]
            rows = convert.canonical(pairs, [title,year,unit,kind,agency,source], 'world')
            if len(rows)<100 or any(Decimal(r[1])<0 for r in rows):
                raise ValueError('Check coverage or negative value: '+key)
            buf = io.StringIO(newline='')
            csv.writer(buf,lineterminator='\n').writerows([convert.HEAD]+rows)
            data = buf.getvalue().encode('utf-8-sig')
            files[output/(key+'.csv')] = data
            observations[code,year] = {r[0]: Decimal(r[1]) for r in rows}
            vals = json.dumps([r[:2] for r in rows],ensure_ascii=False,separators=(',',':')).encode()
            result[key] = dict(csv='https://hch-stack.github.io/GeoTeachAI/official/'+key+'.csv',
                rows=len(rows),title=title,year=year,unit=unit,kind=kind,agency=agency,
                source=source,download=url,fields=['countryiso3code','value'],
                credit=f"The World Bank: World Development Indicators, {code}, {info['name']}. " + ' '.join(info['sourceOrganization'].split()) + '。GeoTeachAI 節錄並整理為製圖欄位。',
                license='CC BY 4.0 及世界銀行附加條款',terms='https://data.worldbank.org/summary-terms-of-use',
                license_evidence=terms,limit=limit,raw_sha256=digest(raw),values_sha256=digest(vals),
                csv_sha256=digest(data),scope='world',series=series)
    # Arithmetic consistency only. These indicators share upstream sources.
    for year in ('2018','2019','2020','2021','2022','2023'):
        tests = [
            ('SP.URB.TOTL SP.RUR.TOTL SP.POP.TOTL',lambda u,r,p: abs(u+r-p)<=1),
            ('SP.URB.TOTL.IN.ZS SP.RUR.TOTL.ZS',lambda u,r: abs(u+r-100)<=Decimal('0.001')),
            ('SP.POP.0014.TO.ZS SP.POP.1564.TO.ZS SP.POP.65UP.TO.ZS',
             lambda a,b,c: abs(a+b+c-100)<=Decimal('0.001')),
        ]
        for codes,check in tests:
            maps = [observations[code,year] for code in codes.split()]
            common = set.intersection(*(set(m) for m in maps))
            if len(common)<100 or not all(check(*(m[g] for m in maps)) for g in common):
                raise ValueError('Recheck indicator consistency: '+year+' '+codes)
    for path,data in files.items():
        path.write_bytes(data)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    for path in (args.cache,args.output):
        path.mkdir(exist_ok=True,parents=True)
    registry = build(args.cache,args.output)
    args.manifest.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(registry),'tables,',sum(r['rows'] for r in registry.values()),'rows')
