#!/usr/bin/env python3
"""Python 3.9+，僅用標準庫。用 python convert.py taiwan / income / world 或 python convert.py csv --help。"""
import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import urlopen

HEAD = '地區,數值,指標,年份,單位,類型,來源,網址'.split(',')
MAX = 8 * 1024 * 1024
COUNTIES = set('南投縣 嘉義市 嘉義縣 基隆市 宜蘭縣 屏東縣 彰化縣 新北市 新竹市 新竹縣 桃園市 澎湖縣 臺中市 臺北市 臺南市 臺東縣 花蓮縣 苗栗縣 連江縣 金門縣 雲林縣 高雄市'.split())
WORLD = set('ABW AFG AGO AIA ALA ALB AND ARE ARG ARM ASM ATA ATF ATG AUS AUT AZE BDI BEL BEN BFA BGD BGR BHR BHS BIH BLM BLR BLZ BMU BOL BRA BRB BRN BTN BWA CAF CAN CHE CHL CHN CIV CMR COD COG COK COL COM CPV CRI CUB CUW CYM CYP CZE DEU DJI DMA DNK DOM DZA ECU EGY ERI ESH ESP EST ETH FIN FJI FLK FRA FRO FSM GAB GBR GEO GGY GHA GIN GMB GNB GNQ GRC GRD GRL GTM GUM GUY HKG HMD HND HRV HTI HUN IDN IMN IND IOT IRL IRN IRQ ISL ISR ITA JAM JEY JOR JPN KAZ KEN KGZ KHM KIR KNA KOR KWT LAO LBN LBR LBY LCA LIE LKA LSO LTU LUX LVA MAC MAF MAR MCO MDA MDG MDV MEX MHL MKD MLI MLT MMR MNE MNG MNP MOZ MRT MSR MUS MWI MYS NAM NCL NER NFK NGA NIC NIU NLD NOR NPL NRU NZL OMN PAK PAN PCN PER PHL PLW PNG POL PRI PRK PRT PRY PSE PYF QAT ROU RUS RWA SAU SDN SEN SGP SGS SHN SLB SLE SLV SMR SOM SPM SRB SSD STP SUR SVK SVN SWE SWZ SXM SYC SYR TCA TCD TGO THA TJK TKM TLS TON TTO TUN TUR TUV TWN TZA UGA UKR URY USA UZB VAT VCT VEN VGB VIR VNM VUT WLF WSM YEM ZAF ZMB ZWE'.split())
# No interpolated, regional, or unidentified rows in these pinned examples.
SAMPLES = {
    'taiwan': ('https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0620104&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fld0=1&codspc0=0,2,3,2,6,1,9,1,12,1,15,17,&rdm=NIirnBpa&ym=11400&ymt=11400', '刑案發生率（按機關別）','2025','件／十萬人口','強度','內政部統計處','https://data.gov.tw/dataset/103351'),
    'income': ('https://www.fia.gov.tw/WEB/fia/ias/ias112/112_8-1.csv', '綜所稅申報每戶平均總所得','2023','千元／納稅單位','強度','財政部財政資訊中心','https://data.gov.tw/dataset/17963'),
    'world': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.ZS?date=2022&format=json&per_page=400', '可耕地占土地面積','2022','%','百分比','世界銀行 WDI／FAO','https://data.worldbank.org/indicator/AG.LND.ARBL.ZS'),
}

# Original short names remain stable. New entries identify the year explicitly.
for _year in ('2022','2023','2024'):
    _url,_title,_,*_fields=SAMPLES['taiwan']
    _roc=str(int(_year)-1911)
    SAMPLES['taiwan'+_year]=(_url.replace('11400',_roc+'00'),_title,_year,*_fields)
for _year in ('2021','2022'):
    _url,_title,_,*_fields=SAMPLES['income']
    _roc=str(int(_year)-1911)
    SAMPLES['income'+_year]=(_url.replace('112',_roc),_title,_year,*_fields)
for _year in ('2020','2021','2022'):
    _url,_title,_,*_fields=SAMPLES['world']
    _url=_url.replace('date=2022','date='+_year)
    if _year!='2022':
        SAMPLES['world'+_year]=(_url,_title,_year,*_fields)
    SAMPLES['forest'+_year]=(_url.replace('AG.LND.ARBL.ZS','AG.LND.FRST.ZS'),
        '森林占土地面積',_year,'%','百分比','世界銀行 WDI／FAO','https://data.worldbank.org/indicator/AG.LND.FRST.ZS')

# SHA-256 of selected, sorted raw indicator values; ignore release timestamp changes.
EXPECTED = {
    "taiwan": "fc0337f32a3bcffbe17f0d0341f3e314614512914b00289c330704cdb0a6a4c3",
    "income": "3242e8079216c41e442b8fdb1786e88ac5831fe3c38493772caf1664f7fdf602",
    "world": "c3d6ce75082c2e059326cc279b844a7354d1945c953791cb518cd038a54d57eb",
    "taiwan2022": "8aeaa99979fbd1164acfb1abd781ce32342bd0090fa35e9e5647e2ec58e6a1c5",
    "taiwan2023": "bb02efaa86504d1cc2e3cf9ed37e2893ea8b4854c91ce1f594cfde524081f122",
    "taiwan2024": "475a2e8e930e130e2448c455cc5de6cd5bd7c0870c8c0f58d962a6485e51a5d7",
    "income2021": "54157ca3e2b8e59250710141d1c6e71550131338b143ad6201075fd32fff6b32",
    "income2022": "1c7a31d804f839aa8e55fbb93e991fd5bafcb12f198127ebaa6a9996c14a566b",
    "world2020": "e2d8bc73ee581207bd8653144cce64ae57f66a1c61b69dce003c9ed57d067025",
    "forest2020": "c74fce434fe2b62511e27f7e91c8a949054070f33b33c44b0dce44579ab6e8e9",
    "world2021": "7264660c6f7bad3fa2a68a853f17e972baf5a3fc65a244502db43cd9b6d310aa",
    "forest2021": "fecb9f333e7d6f6eb0567eafe8b0c9b8dee186744e05cefd7e6cd2e10c98b5da",
    "forest2022": "eac404729660b5fcbaa58d016748111abdc0c5e4a844a648243a97c0db604d8d"
}

def read_bytes(file):
    data = file.read(MAX+1)
    if not data or len(data)>MAX:
        raise ValueError('資料為空或超過 8 MiB。')
    return data

def download(name):
    with urlopen(SAMPLES[name][0],timeout=35) as response:
        if response.status!=200 or urlsplit(response.geturl()).hostname!=urlsplit(SAMPLES[name][0]).hostname:
            raise ValueError('無法確認下載來源。')
        return read_bytes(response)

def parse_csv(raw):
    reader = csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    header = [s.strip().lstrip('\ufeff') for s in next(reader,[])]
    if not header or '' in header or len(set(header))!=len(header):
        raise ValueError('欄位名稱缺漏或重複。')
    rows=[]
    for row in reader:
        if not row:continue
        if len(row)!=len(header):raise ValueError('資料欄數不符。')
        rows.append([s.strip() for s in row])
    return header,rows

def canonical(pairs,meta,scope):
    title,year,unit,kind,source,url=meta
    if len(title)>18 or len(unit)>12 or len(source)>26 or any(s.strip()!=s or '<' in s or '>' in s for s in meta):
        raise ValueError('請縮短指標、單位與機關名稱至 18、12、26 字內，勿含角括號或首尾空白。')
    if scope not in ('county','world'):raise ValueError('地區須為臺灣縣市或世界經濟體。')
    if not re.fullmatch(r'[1-9][0-9]{3}',year):raise ValueError('年份須用四位西元年。')
    if any(not s.strip() or s.strip()[0] in '=+-@' or re.search(r'[\x00-\x1f]',s) for s in meta):
        raise ValueError('欄位空白或含不安全文字。')
    link=urlsplit(url)
    if link.scheme!='https' or not link.hostname or link.username or link.password or re.search(r'\s',url):
        raise ValueError('來源網址須為不含帳號的 HTTPS 網址。')
    if kind not in ('百分比','強度','總量') or (kind=='百分比')!=(unit=='%') or (kind!='百分比' and re.search('[%％]',unit)):
        raise ValueError('百分比只用 %，其他類型請核對單位。')
    places=COUNTIES if scope=='county' else WORLD
    selected={}
    for region,val in pairs:
        if region not in places or region in selected:raise ValueError('地區重複或無底圖配對：'+region)
        val=str(val)
        if not re.fullmatch(r'-?[0-9]{1,15}(?:\.[0-9]{1,28})?',val):
            raise ValueError(region+' 須提供十進位數字，缺值不可自動補零。')
        number=Decimal(val)
        if abs(number)>10**14 or (kind=='百分比' and not 0<=number<=100) or (kind=='總量' and number<0):
            raise ValueError(region+' 數值超出指標範圍。')
        selected[region]=val
    if len(selected)<2:raise ValueError('同一年至少需要兩個地區。')
    return [[place,selected[place],*meta] for place in sorted(selected)]

def generic(raw,area,value,period,meta,scope):
    header,table=parse_csv(raw)
    if len(set([area,value,period]))!=3:raise ValueError('地區、數值、年份應使用不同欄位。')
    a,v,y=[header.index(field) for field in (area,value,period)]
    if any(not re.fullmatch(r'[1-9][0-9]{3}',r[y]) for r in table):
        raise ValueError('每一列都要有四位西元年。')
    return canonical([(r[a],r[v]) for r in table if r[y]==meta[1]],meta,scope)

def official(name,raw):
    _,*meta=SAMPLES[name]
    world=name.startswith(('world','forest'))
    if world:
        indicator=meta[-1].rsplit('/',1)[-1]
        header,table=json.loads(raw.decode('utf-8-sig'),parse_float=Decimal)
        if header['sourceid']!='2' or header['pages']!=1 or header['page']!=1 or header['total']!=len(table):
            raise ValueError('世界銀行資料庫或分頁不符。')
        pairs=[]
        for r in table:
            if r['indicator']['id']!=indicator or r['date']!=meta[1]:raise ValueError('指標或年份不符。')
            if r['countryiso3code'] in WORLD and r['value'] is not None:
                pairs.append((r['countryiso3code'],r['value']))
    else:
        header,table=parse_csv(raw)
        if name.startswith('taiwan'):
            if header!=['刑案發生及破獲率','刑案發生率_件_10萬人口']:raise ValueError('刑案欄位變更。')
            prefix=str(int(meta[1])-1911)+'年/ '
            pairs=[(label[len(prefix):],value) for label,value in table
                   if label.startswith(prefix) and label[len(prefix):] not in ('署所屬機關','機關別總計')]
        else:
            if header[:4]!=['縣市別','納稅單位(戶)','總所得','平均數'] or table[-1][0]!='合計':
                raise ValueError('綜所稅欄位變更。')
            if sum(int(r[1]) for r in table[:-1])!=int(table[-1][1]):raise ValueError('納稅單位合計不符。')
            pairs=[]
            for place,count,total,mean,*_ in table[:-1]:
                if int(count)<=0 or abs(Decimal(total)/int(count)-Decimal(mean))>Decimal('.5'):
                    raise ValueError('單位平均所得與合計數不符。')
                pairs.append((place,mean))
    result=canonical(pairs,meta,'world' if world else 'county')
    digest=hashlib.sha256(json.dumps([r[:2] for r in result],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if digest!=EXPECTED[name]:raise ValueError('與核定快照不同，請先查明官方修訂、缺列或口徑變化，停止輸出。')
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='mode',required=True)
    for key in [*SAMPLES,'csv']:
        cmd=commands.add_parser(key)
        cmd.add_argument('-o','--output',default=key+'.csv' if key!='csv' else 'converted.csv')
        cmd.add_argument('--input',required=key=='csv',help='本機 UTF-8 原始資料檔')
        if key=='csv':
            for field in ['area','value','period','title','year','unit','source','url']:
                cmd.add_argument('--'+field,required=True)
            cmd.add_argument('--kind',required=True,choices=['百分比','總量','強度'])
            cmd.add_argument('--scope',required=True,choices=['county','world'])
    args=parser.parse_args()
    if args.input:
        with Path(args.input).open('rb') as f:raw=read_bytes(f)
    else:raw=download(args.mode)
    if args.mode=='csv':
        meta=[args.title,args.year,args.unit,args.kind,args.source,args.url]
        records=generic(raw,args.area,args.value,args.period,meta,args.scope)
    else:
        records=official(args.mode,raw)
    with Path(args.output).open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(HEAD)
        writer.writerows(records)
    print(args.output,len(records),'筆',records[0][2:6],'請核對年份、授權、來源與統計口徑。')

if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,IndexError,TypeError,ArithmeticError,OSError,csv.Error) as exc:
        sys.exit('未完成轉換。'+str(exc))
