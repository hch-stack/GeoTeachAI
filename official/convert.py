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
# BEGIN generated source pins
SAMPLES = {
    'taiwan': ('https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0620104&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fld0=1&codspc0=0,2,3,2,6,1,9,1,12,1,15,17,&rdm=NIirnBpa&ym=11400&ymt=11400', '刑案發生率（按機關別）', '2025', '件／十萬人口', '強度', '內政部統計處', 'https://data.gov.tw/dataset/103351'),
    'income': ('https://www.fia.gov.tw/WEB/fia/ias/ias112/112_8-1.csv', '綜所稅申報每戶平均總所得', '2023', '千元／納稅單位', '強度', '財政部財政資訊中心', 'https://data.gov.tw/dataset/17963'),
    'world': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.ZS?date=2022&format=json&per_page=400', '可耕地占土地面積', '2022', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.ZS'),
    'taiwan2022': ('https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0620104&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fld0=1&codspc0=0,2,3,2,6,1,9,1,12,1,15,17,&rdm=NIirnBpa&ym=11100&ymt=11100', '刑案發生率（按機關別）', '2022', '件／十萬人口', '強度', '內政部統計處', 'https://data.gov.tw/dataset/103351'),
    'taiwan2023': ('https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0620104&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fld0=1&codspc0=0,2,3,2,6,1,9,1,12,1,15,17,&rdm=NIirnBpa&ym=11200&ymt=11200', '刑案發生率（按機關別）', '2023', '件／十萬人口', '強度', '內政部統計處', 'https://data.gov.tw/dataset/103351'),
    'taiwan2024': ('https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0620104&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fld0=1&codspc0=0,2,3,2,6,1,9,1,12,1,15,17,&rdm=NIirnBpa&ym=11300&ymt=11300', '刑案發生率（按機關別）', '2024', '件／十萬人口', '強度', '內政部統計處', 'https://data.gov.tw/dataset/103351'),
    'income2021': ('https://www.fia.gov.tw/WEB/fia/ias/ias110/110_8-1.csv', '綜所稅申報每戶平均總所得', '2021', '千元／納稅單位', '強度', '財政部財政資訊中心', 'https://data.gov.tw/dataset/17963'),
    'income2022': ('https://www.fia.gov.tw/WEB/fia/ias/ias111/111_8-1.csv', '綜所稅申報每戶平均總所得', '2022', '千元／納稅單位', '強度', '財政部財政資訊中心', 'https://data.gov.tw/dataset/17963'),
    'world2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.ZS?date=2020&format=json&per_page=400', '可耕地占土地面積', '2020', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.ZS'),
    'forest2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.ZS?date=2020&format=json&per_page=400', '森林占土地面積', '2020', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.ZS'),
    'world2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.ZS?date=2021&format=json&per_page=400', '可耕地占土地面積', '2021', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.ZS'),
    'forest2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.ZS?date=2021&format=json&per_page=400', '森林占土地面積', '2021', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.ZS'),
    'forest2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.ZS?date=2022&format=json&per_page=400', '森林占土地面積', '2022', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.ZS'),
    'twlocalhomes2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍戶數', '2023', '戶', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalpop2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalmale2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍男性人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalfemale2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍女性人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchild2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍0–14 歲人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworking2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍15–64 歲人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalsenior2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍65 歲以上人口數', '2023', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchildpct2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍0–14 歲人口占比', '2023', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworkingpct2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍15–64 歲人口占比', '2023', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalseniorpct2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍65 歲以上人口占比', '2023', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocaldependency2023': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/845BB745-7A33-4AE0-8B54-9C7E24E6037D/download', '年底戶籍扶養比', '2023', '人／百名工作年齡人口', '強度', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocal601area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal601harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201area2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年種植面積', '2023', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201harvest2023': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=112&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年收量', '2023', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocalhomes2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍戶數', '2024', '戶', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalpop2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalmale2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍男性人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalfemale2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍女性人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchild2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍0–14 歲人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworking2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍15–64 歲人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalsenior2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍65 歲以上人口數', '2024', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchildpct2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍0–14 歲人口占比', '2024', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworkingpct2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍15–64 歲人口占比', '2024', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalseniorpct2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍65 歲以上人口占比', '2024', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocaldependency2024': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/6CE62A07-0C48-4ADB-A679-48C4752E33BD/download', '年底戶籍扶養比', '2024', '人／百名工作年齡人口', '強度', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocal601area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal601harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201area2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年種植面積', '2024', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201harvest2024': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=113&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年收量', '2024', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocalhomes2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍戶數', '2025', '戶', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalpop2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalmale2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍男性人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalfemale2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍女性人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchild2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍0–14 歲人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworking2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍15–64 歲人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalsenior2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍65 歲以上人口數', '2025', '人', '總量', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalchildpct2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍0–14 歲人口占比', '2025', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalworkingpct2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍15–64 歲人口占比', '2025', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocalseniorpct2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍65 歲以上人口占比', '2025', '%', '百分比', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocaldependency2025': ('https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/2C7688CB-B505-4D00-B11C-66C4D31B024F/resource/008BCB78-3608-48AB-8431-BB7377340424/download', '年底戶籍扶養比', '2025', '人／百名工作年齡人口', '強度', '內政部戶政司', 'https://data.gov.tw/dataset/77132'),
    'twlocal601area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal601harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=601&isPrint=&desc_asc=desc', '香蕉全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal602harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=602&isPrint=&desc_asc=desc', '鳳梨全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal620harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=620&isPrint=&desc_asc=desc', '本地種芒果全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal621harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=621&isPrint=&desc_asc=desc', '改良種芒果全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal305harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=305&isPrint=&desc_asc=desc', '茶全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal419harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=419&isPrint=&desc_asc=desc', '甘藍全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal001harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=001&isPrint=&desc_asc=desc', '硬質玉米全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal002harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=002&isPrint=&desc_asc=desc', '食用玉米全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201area2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年種植面積', '2025', '公頃', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'twlocal201harvest2025': ('https://agr.afa.gov.tw/afa/pgcropmeaqty_all.jsp?accountingyear=114&item=03&crop=201&isPrint=&desc_asc=desc', '甘藷全年收量', '2025', '公斤', '總量', '農業部農糧署', 'https://data.gov.tw/dataset/7302'),
    'wdisppoptotl2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2019&format=json&per_page=400', '總人口', '2019', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppoptotl2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2020&format=json&per_page=400', '總人口', '2020', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppoptotl2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2021&format=json&per_page=400', '總人口', '2021', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppoptotl2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2022&format=json&per_page=400', '總人口', '2022', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppop65uptozs2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2019&format=json&per_page=400', '65歲以上人口占比', '2019', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop65uptozs2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2020&format=json&per_page=400', '65歲以上人口占比', '2020', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop65uptozs2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2021&format=json&per_page=400', '65歲以上人口占比', '2021', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop65uptozs2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2022&format=json&per_page=400', '65歲以上人口占比', '2022', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop0014tozs2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2019&format=json&per_page=400', '0至14歲人口占比', '2019', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop0014tozs2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2020&format=json&per_page=400', '0至14歲人口占比', '2020', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop0014tozs2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2021&format=json&per_page=400', '0至14歲人口占比', '2021', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop0014tozs2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2022&format=json&per_page=400', '0至14歲人口占比', '2022', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop1564tozs2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2019&format=json&per_page=400', '15至64歲人口占比', '2019', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdisppop1564tozs2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2020&format=json&per_page=400', '15至64歲人口占比', '2020', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdisppop1564tozs2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2021&format=json&per_page=400', '15至64歲人口占比', '2021', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdisppop1564tozs2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2022&format=json&per_page=400', '15至64歲人口占比', '2022', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdispurbtotlinzs2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2019&format=json&per_page=400', '都市人口占比', '2019', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdispurbtotlinzs2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2020&format=json&per_page=400', '都市人口占比', '2020', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdispurbtotlinzs2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2021&format=json&per_page=400', '都市人口占比', '2021', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdispurbtotlinzs2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2022&format=json&per_page=400', '都市人口占比', '2022', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdisprurtotlzs2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2019&format=json&per_page=400', '鄉村人口占比', '2019', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdisprurtotlzs2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2020&format=json&per_page=400', '鄉村人口占比', '2020', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdisprurtotlzs2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2021&format=json&per_page=400', '鄉村人口占比', '2021', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdisprurtotlzs2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2022&format=json&per_page=400', '鄉村人口占比', '2022', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdispurbtotl2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2019&format=json&per_page=400', '都市人口', '2019', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdispurbtotl2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2020&format=json&per_page=400', '都市人口', '2020', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdispurbtotl2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2021&format=json&per_page=400', '都市人口', '2021', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdispurbtotl2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2022&format=json&per_page=400', '都市人口', '2022', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdisprurtotl2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2019&format=json&per_page=400', '鄉村人口', '2019', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdisprurtotl2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2020&format=json&per_page=400', '鄉村人口', '2020', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdisprurtotl2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2021&format=json&per_page=400', '鄉村人口', '2021', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdisprurtotl2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2022&format=json&per_page=400', '鄉村人口', '2022', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdispdynle00in2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2019&format=json&per_page=400', '出生時平均餘命', '2019', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdynle00in2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2020&format=json&per_page=400', '出生時平均餘命', '2020', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdynle00in2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2021&format=json&per_page=400', '出生時平均餘命', '2021', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdynle00in2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2022&format=json&per_page=400', '出生時平均餘命', '2022', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdyncbrtin2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2019&format=json&per_page=400', '粗出生率', '2019', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncbrtin2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2020&format=json&per_page=400', '粗出生率', '2020', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncbrtin2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2021&format=json&per_page=400', '粗出生率', '2021', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncbrtin2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2022&format=json&per_page=400', '粗出生率', '2022', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncdrtin2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2019&format=json&per_page=400', '粗死亡率', '2019', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyncdrtin2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2020&format=json&per_page=400', '粗死亡率', '2020', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyncdrtin2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2021&format=json&per_page=400', '粗死亡率', '2021', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyncdrtin2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2022&format=json&per_page=400', '粗死亡率', '2022', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyntfrtin2019': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2019&format=json&per_page=400', '總生育率', '2019', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdispdyntfrtin2020': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2020&format=json&per_page=400', '總生育率', '2020', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdispdyntfrtin2021': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2021&format=json&per_page=400', '總生育率', '2021', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdispdyntfrtin2022': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2022&format=json&per_page=400', '總生育率', '2022', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdienpopdnst2019': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2019&format=json&per_page=400', '人口密度', '2019', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdienpopdnst2020': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2020&format=json&per_page=400', '人口密度', '2020', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdienpopdnst2021': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2021&format=json&per_page=400', '人口密度', '2021', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdienpopdnst2022': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2022&format=json&per_page=400', '人口密度', '2022', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdiaglndagrizs2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2019&format=json&per_page=400', '農業用地占陸地面積', '2019', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndagrizs2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2020&format=json&per_page=400', '農業用地占陸地面積', '2020', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndagrizs2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2021&format=json&per_page=400', '農業用地占陸地面積', '2021', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndagrizs2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2022&format=json&per_page=400', '農業用地占陸地面積', '2022', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndcropzs2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2019&format=json&per_page=400', '永久作物用地占陸地面積', '2019', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndcropzs2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2020&format=json&per_page=400', '永久作物用地占陸地面積', '2020', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndcropzs2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2021&format=json&per_page=400', '永久作物用地占陸地面積', '2021', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndcropzs2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2022&format=json&per_page=400', '永久作物用地占陸地面積', '2022', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndagrik22019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2019&format=json&per_page=400', '農業用地面積', '2019', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndagrik22020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2020&format=json&per_page=400', '農業用地面積', '2020', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndagrik22021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2021&format=json&per_page=400', '農業用地面積', '2021', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndagrik22022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2022&format=json&per_page=400', '農業用地面積', '2022', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndfrstk22019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2019&format=json&per_page=400', '森林面積', '2019', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndfrstk22020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2020&format=json&per_page=400', '森林面積', '2020', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndfrstk22021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2021&format=json&per_page=400', '森林面積', '2021', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndfrstk22022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2022&format=json&per_page=400', '森林面積', '2022', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndarblhapc2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2019&format=json&per_page=400', '每人可耕地面積', '2019', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblhapc2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2020&format=json&per_page=400', '每人可耕地面積', '2020', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblhapc2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2021&format=json&per_page=400', '每人可耕地面積', '2021', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblhapc2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2022&format=json&per_page=400', '每人可耕地面積', '2022', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblha2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2019&format=json&per_page=400', '可耕地面積', '2019', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiaglndarblha2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2020&format=json&per_page=400', '可耕地面積', '2020', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiaglndarblha2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2021&format=json&per_page=400', '可耕地面積', '2021', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiaglndarblha2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2022&format=json&per_page=400', '可耕地面積', '2022', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiagyldcrelkg2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2019&format=json&per_page=400', '穀物單位面積產量', '2019', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagyldcrelkg2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2020&format=json&per_page=400', '穀物單位面積產量', '2020', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagyldcrelkg2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2021&format=json&per_page=400', '穀物單位面積產量', '2021', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagyldcrelkg2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2022&format=json&per_page=400', '穀物單位面積產量', '2022', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagprdcrelmt2019': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2019&format=json&per_page=400', '穀物產量', '2019', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagprdcrelmt2020': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2020&format=json&per_page=400', '穀物產量', '2020', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagprdcrelmt2021': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2021&format=json&per_page=400', '穀物產量', '2021', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagprdcrelmt2022': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2022&format=json&per_page=400', '穀物產量', '2022', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagsrftotlk22019': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2019&format=json&per_page=400', '總面積', '2019', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiagsrftotlk22020': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2020&format=json&per_page=400', '總面積', '2020', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiagsrftotlk22021': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2021&format=json&per_page=400', '總面積', '2021', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiagsrftotlk22022': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2022&format=json&per_page=400', '總面積', '2022', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiaglndtotlk22019': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2019&format=json&per_page=400', '陸地面積', '2019', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiaglndtotlk22020': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2020&format=json&per_page=400', '陸地面積', '2020', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiaglndtotlk22021': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2021&format=json&per_page=400', '陸地面積', '2021', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiaglndtotlk22022': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2022&format=json&per_page=400', '陸地面積', '2022', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiegelcaccszs2019': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2019&format=json&per_page=400', '可取得電力的人口占比', '2019', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdiegelcaccszs2020': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2020&format=json&per_page=400', '可取得電力的人口占比', '2020', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdiegelcaccszs2021': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2021&format=json&per_page=400', '可取得電力的人口占比', '2021', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdiegelcaccszs2022': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2022&format=json&per_page=400', '可取得電力的人口占比', '2022', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdienghgallpccear52019': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2019&format=json&per_page=400', '人均溫室氣體排放量', '2019', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgallpccear52020': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2020&format=json&per_page=400', '人均溫室氣體排放量', '2020', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgallpccear52021': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2021&format=json&per_page=400', '人均溫室氣體排放量', '2021', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgallpccear52022': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2022&format=json&per_page=400', '人均溫室氣體排放量', '2022', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgco2pccear52019': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2019&format=json&per_page=400', '人均二氧化碳排放量', '2019', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
    'wdienghgco2pccear52020': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2020&format=json&per_page=400', '人均二氧化碳排放量', '2020', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
    'wdienghgco2pccear52021': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2021&format=json&per_page=400', '人均二氧化碳排放量', '2021', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
    'wdienghgco2pccear52022': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2022&format=json&per_page=400', '人均二氧化碳排放量', '2022', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
    'wdisppoptotl2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2018&format=json&per_page=400', '總人口', '2018', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppoptotl2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=2023&format=json&per_page=400', '總人口', '2023', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.POP.TOTL'),
    'wdisppop65uptozs2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2018&format=json&per_page=400', '65歲以上人口占比', '2018', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop65uptozs2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.65UP.TO.ZS?date=2023&format=json&per_page=400', '65歲以上人口占比', '2023', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS'),
    'wdisppop0014tozs2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2018&format=json&per_page=400', '0至14歲人口占比', '2018', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop0014tozs2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.0014.TO.ZS?date=2023&format=json&per_page=400', '0至14歲人口占比', '2023', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.0014.TO.ZS'),
    'wdisppop1564tozs2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2018&format=json&per_page=400', '15至64歲人口占比', '2018', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdisppop1564tozs2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.POP.1564.TO.ZS?date=2023&format=json&per_page=400', '15至64歲人口占比', '2023', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.POP.1564.TO.ZS'),
    'wdispurbtotlinzs2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2018&format=json&per_page=400', '都市人口占比', '2018', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdispurbtotlinzs2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL.IN.ZS?date=2023&format=json&per_page=400', '都市人口占比', '2023', '%', '百分比', '世界銀行 WDI／聯合國', 'https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS'),
    'wdisprurtotlzs2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2018&format=json&per_page=400', '鄉村人口占比', '2018', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdisprurtotlzs2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL.ZS?date=2023&format=json&per_page=400', '鄉村人口占比', '2023', '%', '百分比', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL.ZS'),
    'wdispurbtotl2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2018&format=json&per_page=400', '都市人口', '2018', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdispurbtotl2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.URB.TOTL?date=2023&format=json&per_page=400', '都市人口', '2023', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.URB.TOTL'),
    'wdisprurtotl2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2018&format=json&per_page=400', '鄉村人口', '2018', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdisprurtotl2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.RUR.TOTL?date=2023&format=json&per_page=400', '鄉村人口', '2023', '人', '總量', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.RUR.TOTL'),
    'wdispdynle00in2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2018&format=json&per_page=400', '出生時平均餘命', '2018', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdynle00in2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.LE00.IN?date=2023&format=json&per_page=400', '出生時平均餘命', '2023', '歲', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.LE00.IN'),
    'wdispdyncbrtin2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2018&format=json&per_page=400', '粗出生率', '2018', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncbrtin2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CBRT.IN?date=2023&format=json&per_page=400', '粗出生率', '2023', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CBRT.IN'),
    'wdispdyncdrtin2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2018&format=json&per_page=400', '粗死亡率', '2018', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyncdrtin2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.CDRT.IN?date=2023&format=json&per_page=400', '粗死亡率', '2023', '‰', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.CDRT.IN'),
    'wdispdyntfrtin2018': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2018&format=json&per_page=400', '總生育率', '2018', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdispdyntfrtin2023': ('https://api.worldbank.org/v2/country/all/indicator/SP.DYN.TFRT.IN?date=2023&format=json&per_page=400', '總生育率', '2023', '人／婦女', '強度', '世界銀行 WDI／聯合國等', 'https://data.worldbank.org/indicator/SP.DYN.TFRT.IN'),
    'wdienpopdnst2018': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2018&format=json&per_page=400', '人口密度', '2018', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdienpopdnst2023': ('https://api.worldbank.org/v2/country/all/indicator/EN.POP.DNST?date=2023&format=json&per_page=400', '人口密度', '2023', '人／平方公里', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/EN.POP.DNST'),
    'wdiaglndagrizs2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2018&format=json&per_page=400', '農業用地占陸地面積', '2018', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndagrizs2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.ZS?date=2023&format=json&per_page=400', '農業用地占陸地面積', '2023', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.ZS'),
    'wdiaglndcropzs2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2018&format=json&per_page=400', '永久作物用地占陸地面積', '2018', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndcropzs2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.CROP.ZS?date=2023&format=json&per_page=400', '永久作物用地占陸地面積', '2023', '%', '百分比', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.CROP.ZS'),
    'wdiaglndagrik22018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2018&format=json&per_page=400', '農業用地面積', '2018', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndagrik22023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.AGRI.K2?date=2023&format=json&per_page=400', '農業用地面積', '2023', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.AGRI.K2'),
    'wdiaglndfrstk22018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2018&format=json&per_page=400', '森林面積', '2018', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndfrstk22023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2?date=2023&format=json&per_page=400', '森林面積', '2023', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.FRST.K2'),
    'wdiaglndarblhapc2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2018&format=json&per_page=400', '每人可耕地面積', '2018', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblhapc2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA.PC?date=2023&format=json&per_page=400', '每人可耕地面積', '2023', '公頃／人', '強度', '世界銀行 WDI／FAO等', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA.PC'),
    'wdiaglndarblha2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2018&format=json&per_page=400', '可耕地面積', '2018', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiaglndarblha2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.ARBL.HA?date=2023&format=json&per_page=400', '可耕地面積', '2023', '公頃', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.ARBL.HA'),
    'wdiagyldcrelkg2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2018&format=json&per_page=400', '穀物單位面積產量', '2018', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagyldcrelkg2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG?date=2023&format=json&per_page=400', '穀物單位面積產量', '2023', '公斤／公頃', '強度', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.YLD.CREL.KG'),
    'wdiagprdcrelmt2018': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2018&format=json&per_page=400', '穀物產量', '2018', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagprdcrelmt2023': ('https://api.worldbank.org/v2/country/all/indicator/AG.PRD.CREL.MT?date=2023&format=json&per_page=400', '穀物產量', '2023', '公噸', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.PRD.CREL.MT'),
    'wdiagsrftotlk22018': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2018&format=json&per_page=400', '總面積', '2018', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiagsrftotlk22023': ('https://api.worldbank.org/v2/country/all/indicator/AG.SRF.TOTL.K2?date=2023&format=json&per_page=400', '總面積', '2023', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.SRF.TOTL.K2'),
    'wdiaglndtotlk22018': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2018&format=json&per_page=400', '陸地面積', '2018', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiaglndtotlk22023': ('https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?date=2023&format=json&per_page=400', '陸地面積', '2023', '平方公里', '總量', '世界銀行 WDI／FAO', 'https://data.worldbank.org/indicator/AG.LND.TOTL.K2'),
    'wdiegelcaccszs2018': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2018&format=json&per_page=400', '可取得電力的人口占比', '2018', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdiegelcaccszs2023': ('https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?date=2023&format=json&per_page=400', '可取得電力的人口占比', '2023', '%', '百分比', '世界銀行 WDI／世界銀行', 'https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS'),
    'wdienghgallpccear52018': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2018&format=json&per_page=400', '人均溫室氣體排放量', '2018', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgallpccear52023': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.ALL.PC.CE.AR5?date=2023&format=json&per_page=400', '人均溫室氣體排放量', '2023', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5'),
    'wdienghgco2pccear52018': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2018&format=json&per_page=400', '人均二氧化碳排放量', '2018', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
    'wdienghgco2pccear52023': ('https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2023&format=json&per_page=400', '人均二氧化碳排放量', '2023', '公噸CO₂e／人', '強度', '世界銀行 WDI／JRC、IEA', 'https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5'),
}
EXPECTED = {
    'taiwan': 'fc0337f32a3bcffbe17f0d0341f3e314614512914b00289c330704cdb0a6a4c3',
    'income': '3242e8079216c41e442b8fdb1786e88ac5831fe3c38493772caf1664f7fdf602',
    'world': 'c3d6ce75082c2e059326cc279b844a7354d1945c953791cb518cd038a54d57eb',
    'taiwan2022': '8aeaa99979fbd1164acfb1abd781ce32342bd0090fa35e9e5647e2ec58e6a1c5',
    'taiwan2023': 'bb02efaa86504d1cc2e3cf9ed37e2893ea8b4854c91ce1f594cfde524081f122',
    'taiwan2024': '475a2e8e930e130e2448c455cc5de6cd5bd7c0870c8c0f58d962a6485e51a5d7',
    'income2021': '54157ca3e2b8e59250710141d1c6e71550131338b143ad6201075fd32fff6b32',
    'income2022': '1c7a31d804f839aa8e55fbb93e991fd5bafcb12f198127ebaa6a9996c14a566b',
    'world2020': 'e2d8bc73ee581207bd8653144cce64ae57f66a1c61b69dce003c9ed57d067025',
    'forest2020': 'c74fce434fe2b62511e27f7e91c8a949054070f33b33c44b0dce44579ab6e8e9',
    'world2021': '7264660c6f7bad3fa2a68a853f17e972baf5a3fc65a244502db43cd9b6d310aa',
    'forest2021': 'fecb9f333e7d6f6eb0567eafe8b0c9b8dee186744e05cefd7e6cd2e10c98b5da',
    'forest2022': 'eac404729660b5fcbaa58d016748111abdc0c5e4a844a648243a97c0db604d8d',
    'twlocalhomes2023': '9ecd8da59673d602835c029fd0671281e3ae506e46ff57c21cf6e4a8aaeb5dfa',
    'twlocalpop2023': '4e1ae6d622889b71c92c0abe774e9bd508e82eac7680d45b25e58a2db11aaf7f',
    'twlocalmale2023': '014e47438489250c8f42ff69954b9f774cc1e033a323824b1ef18f7d7f2a0b78',
    'twlocalfemale2023': '097d053293c5408d092994cb2f1f0c6576ef733fc9fe38ad2425959bb0d873da',
    'twlocalchild2023': '175fa8d0250ed0133617e00a81e87aa0d1f268d8c8aac7cd83242af57e374d05',
    'twlocalworking2023': '0bd20f54d6e4bb17ba2826f6a2a417698e26767f31cf26a0c4bf892c11576819',
    'twlocalsenior2023': '1d69c60f44cab31b162000d4c5a9698ecde0a54970f5456218ae706e14f45fd8',
    'twlocalchildpct2023': 'f9fb73f8f8ce7d98d3f0af0d74ffb2a753bd322d8a4d0f32119ef497ac3bef40',
    'twlocalworkingpct2023': 'a9d33274572e2a1885a403975a6fefd0e4b08a86a94186dea0136e7e243014bb',
    'twlocalseniorpct2023': 'ebc182cd0298c8f5e917eb4aac0653c22f427e567dbe90b81e14d00afad5a70b',
    'twlocaldependency2023': '3c8d3a5ddda283ca4577b8fc038b8b242f2153d2d4f74a1139967778af388bfe',
    'twlocal601area2023': 'b2e95d0008085ede16393490a8f8a7c06b8d63d6426e9a9a1c9a7e78e289cc58',
    'twlocal601harvest2023': 'bcfe74213a5069aaf115a5b4e88e988e999e284dda439be3be1e7211b33be6b7',
    'twlocal602area2023': '2c67caba3511e3028c0a3097b9e9447513333c57b39926fa0e2d8ddc80d6201f',
    'twlocal602harvest2023': '34074658ba394a768e60bebc5113cf90bbae1faf422869c2e05cc44c6186571e',
    'twlocal620area2023': '2f1c19d9d5b0041b11105335459aa113615765480fce6d861d2df13d96f05a3a',
    'twlocal620harvest2023': '7ad400371ff62f53d1b7dc0dd8ec5cd2ee1b6cebf4fd42621c62122604b4fd73',
    'twlocal621area2023': '3a3f5d24364a2549250b906eaa36a40dade8f206fad686b5b9a89e4d6c9fa75b',
    'twlocal621harvest2023': 'd372649f67caff640e901194859d1d498e959daab507df01db562f549824f499',
    'twlocal305area2023': 'e204fe0fd81fd5c2e16c83726e2862ac6bfd43ba058b1e3d1551a1435568fea7',
    'twlocal305harvest2023': '9516a3a49969a6667c15f99579d5af3d3503d109b5b94010b3cc2dfb7ec740af',
    'twlocal419area2023': '8a8c62a112b5765d4ac3fb6fe61dc17a9734130db26e15485aa5212d679c8856',
    'twlocal419harvest2023': '6e8988681b7695ade5a6ce55a2ed2c5f760831f13d138341947904b7af20edc8',
    'twlocal001area2023': '232381e8cc6d71a961f511332a17f02092d08f68fc24fbcc6493e00497e3a118',
    'twlocal001harvest2023': '95651b52e90b81c8200f9b34849471b3afc4bd9fb3b3209454a731f114ba5563',
    'twlocal002area2023': 'ee8b575f994c6fa96c0208907f6e495dfad9497165beb499a2c97659d0ea6274',
    'twlocal002harvest2023': 'dba3982c38790b69f407196825817f74e0cd7f4c1e0a9fc29fbe7296ad585151',
    'twlocal201area2023': 'efbc58331cb7ceddc707056c6dce22235896b8e34aa0240c7e3155dbe6981b00',
    'twlocal201harvest2023': '75177461c0300834151a91ef4eb043da784f57f2521186e9721a865784ad5357',
    'twlocalhomes2024': 'c8d777152438a2fde8fde1479d6504e85ca8cb67aa67289ad893158271ae145d',
    'twlocalpop2024': '45204a1a08a4f0d2ddac43ff9621a625bd01f102ce9bb9b6b717f97d2c3b4a19',
    'twlocalmale2024': 'c0fa4e9cf1868bd16d0cb0bcb7c91930e75f7eaa0ff6c0ac8efea757b28e04ef',
    'twlocalfemale2024': '67998ca7a94a2ef3da83d6744e276bcead313149695bac785b5c78e14e15b6ef',
    'twlocalchild2024': '830d860482e35bad425cd54e6859e060c4bbb64e83f7b7a80d8ba94144972d0a',
    'twlocalworking2024': '7eeb88f6cd67f61426aa31d9b07e5420f349a7a88d4b236061ab4f3f8644290a',
    'twlocalsenior2024': 'ac0f8eb79ab753b59ba433dca15d816f3ac786d65902a20ed309355a564758e8',
    'twlocalchildpct2024': '485f3c15c798d2aa06a422443b99326106ce38c5d7b235e9aa88b65e26adfce9',
    'twlocalworkingpct2024': '2d849312e44f0bb6ecf2e0e4b76f0a6cf6117c0a11657ad0dd99d0e646c655fc',
    'twlocalseniorpct2024': 'e424c6a7bf0359e9acfa8ce5cc80e09d2c73c0b63dc42fb722c0d31ba82c0209',
    'twlocaldependency2024': 'f30699ae17882e8c208c00e9d25210e696cc41ea4462598e084bae5566ddfd09',
    'twlocal601area2024': '14db6f38dafa6a2a93fb0515181155c5c7d8e1e6e990e9aae1c9975729d77598',
    'twlocal601harvest2024': 'b37f0caf67083702b6943203bc6d96c56ec16296af07b083336dda3177a24c48',
    'twlocal602area2024': '6db03fa343a3757fd19fd94acc894782ecaf30a1b3dc357fa040fad020e8c32d',
    'twlocal602harvest2024': 'd9c23e0470e6933d6b5b1244973d45cb82977cb8af4eb759478b61bcdc80b4bc',
    'twlocal620area2024': '2616dd206858986f1bea1dc205767cc12e75b4863910078f1c646acb14ec94e4',
    'twlocal620harvest2024': '02381e5e43f4ee494c31377ae6fbe58a2512dabd2b38178c232a393606539ff7',
    'twlocal621area2024': 'd9b3ccf03bd3a980abc4c8ebd188cd5946c9ba67b89a163e8fec9d339f74fce7',
    'twlocal621harvest2024': '41a13454bd8af5f9105bd667fd3d2349bb29694cf7102c752d8db8540c6a5071',
    'twlocal305area2024': 'ad49fd68276b8f86a96751763d00e19ded8b8a03043b69b94f8990e624be8d48',
    'twlocal305harvest2024': '742f0ab088ef273a78310c1d5b075c41a82e9196a78c6e7383235b213afdf045',
    'twlocal419area2024': '54e44a91a461af36e5411927cdc8f8fc4e57cd74fe92484aae564e2f924c652a',
    'twlocal419harvest2024': 'd58e1744f31a435ae1ebc8c50b97247b94242c76849085086ecdd1945c293caa',
    'twlocal001area2024': '21d7453350ae4c7dc517f6cecb7d49f3e138e5eefc013ac9baa4e3ab39f41f79',
    'twlocal001harvest2024': '949ae437e8e289613da42bb51bee66c76da7b0a9851ee6e70c729e57a3a7d27a',
    'twlocal002area2024': '1785a2673797dda7e0c9b5cd551b8111dd5289182fcb982c7898ffcf2335e6ed',
    'twlocal002harvest2024': '9b39531d66c69b2922f51e731b0c3ced301a5151676e42dc0289ae9c48b2dcc3',
    'twlocal201area2024': 'aeff18f93d09fb377562aa0da955dc030207ac19806a5392655fcdfe78dc6cd9',
    'twlocal201harvest2024': '5101f1bf579789dd026de9bc3f721cb08289310659399fa0a5215ffd858d2e6d',
    'twlocalhomes2025': '9b110915f08322fbfc3cf4d5628369d6df3d6e99ceeec86a4f82b8edf0e877d1',
    'twlocalpop2025': '0815e68e88f15d56ce426e413fa35695c9483ce54886cb2401a48999195a37ab',
    'twlocalmale2025': '65a4a20eb0847073d8be4ce106570b0781c13e2e8c6e53e20f243030df8e70f1',
    'twlocalfemale2025': 'c57f3eed5d22cf0d0a00b4fd42335c3d1e632152a38a01fb9f6851e0fe5c4059',
    'twlocalchild2025': '10e8789c7fe01f93f530a44e5704a48e9416f46f0e70888d762a300cee218f00',
    'twlocalworking2025': 'cbb576bd0f995518dca7622bec7f25b326e540f2ee39696e4fa4dd5ffc8fb83e',
    'twlocalsenior2025': '91dbb3b93455e3f4b87cc9fdb50ff743fc2ed9c39641d21a43cbb7569191ee98',
    'twlocalchildpct2025': '174170db9b5d011aed6bc264a44146706236c4f4b0e98d80143c45c2630d65b1',
    'twlocalworkingpct2025': 'b2c7ee41874439e0e808f61c70010e89ed1b193aac8d25b950d77e3a74ab395e',
    'twlocalseniorpct2025': '50fdabebe58f84ef9d899fc3699dbbae4715aa0f96c85f71e5f36a859c5dc701',
    'twlocaldependency2025': '2c17e4e367c46a0b8ff44bd17db204438e3e5c1fc2f36b1c8afa1c5957a69b4c',
    'twlocal601area2025': '5dfe340de7e61803421514a48dd25980288a97e896dc85b281f919b2916997b0',
    'twlocal601harvest2025': 'e17e9d04cf5b323cf56f53cbc3f35f201c176f9700fc70122dd3b43bf9aafb7b',
    'twlocal602area2025': '8084952b6f0f87a5153d27b93cb75dc592e9b369f9ad19c5d287f917109f45aa',
    'twlocal602harvest2025': '450c8ac31f94b707682f22d7074a4475c7a398fbe934abfb697cf329c8f819ce',
    'twlocal620area2025': 'adaf2ffb58d0256b2ac82c2130dd3a3c9778d1fd98ffea5c5014b8dacdcec280',
    'twlocal620harvest2025': 'fadf60f0a3b7ad531b8164042052c01b9247be9f7356baf0472a7b01a12b7ac0',
    'twlocal621area2025': '81ce0dd9eb75ea0e7b14736d1931f0b086cbcfb8a4680dd61820f32af2cbb3cc',
    'twlocal621harvest2025': '11bdc9d54e40926fab6b041befa053187c17c53004889f8ae43d677489f76e85',
    'twlocal305area2025': 'd59f08160ec8d4569e47f706ce1e920c4ecd6a1c9d39c3a9f2d99fedf592b867',
    'twlocal305harvest2025': '32b8667d5041bf8487503f3c348f76d21eab6d1aaafc14431140b39735a7b8f8',
    'twlocal419area2025': '236f07b75160968c1c35072c11d53d9cefd54b74b7fe8a20bde94a6dbaedaa38',
    'twlocal419harvest2025': '0283bef4351c9f9da8ce144c4457a184631b745e76693ba44e4204b5217ed493',
    'twlocal001area2025': 'e8d1dbaec2b56da579cfd7cef8ad1ca62d83fdc150dc6111777454682e8a15e2',
    'twlocal001harvest2025': '1b83013af41da47a7006d8c7720a5376d9c04163c62fe617ad31787b21f6c63b',
    'twlocal002area2025': 'f6f1c64b93eb060ed922a9551a18a344047ab620f79dacd7dfc71a29f0225a9a',
    'twlocal002harvest2025': 'ed608c3aa826f3be89bc2e630be1fe4b303bb77d5b666347f1154e5592df3efd',
    'twlocal201area2025': '74c62c67bc33dbd2d892675a99ff3074a0d98ddc6ff1475862f4504535b1b871',
    'twlocal201harvest2025': '5f9c0a05c1c0137c4a2075b75f3b91c8ac27392d4efad1e705b51dcd66a3501e',
    'wdisppoptotl2019': 'aafb3f262e6513878d8b9400b1b29842a1643cae19b5d9458718142e4b2ee3e8',
    'wdisppoptotl2020': 'd28b687e16a2bedf33233930c872191f98da011f5caed4f5095c9cd998547d4a',
    'wdisppoptotl2021': '9d79f8ef7abc42adfcd1eaa382621e2974c3689bdc33299bb4c890313ac31be6',
    'wdisppoptotl2022': 'bd6d7f0ff063206ec3233549b38b6a72789fa263c243469c812511cf82649822',
    'wdisppop65uptozs2019': '3cfb3dc6f57c08662453d0e84f0016991fd360a28a3a1fc169a367630c3ac028',
    'wdisppop65uptozs2020': '74b7fd2d9bfc29709fb5ac55d6f1d81413f059ca5eee899c21c909891557d279',
    'wdisppop65uptozs2021': 'c7b2cf8079444fa27d0f36250af1e58496ae891e7943976e6e19a4dc9cf6e204',
    'wdisppop65uptozs2022': 'ee1330606cbb6e75f75d07682b5b4a90482314190fe3b6faf4c500c479c3dee7',
    'wdisppop0014tozs2019': '959b52c156f23770673672d494b52da3f1d5490d7ec7258731743ed8a908f4d9',
    'wdisppop0014tozs2020': 'd1afe8c5ec58ed38d3e4fafb7a68176ceee03b7b68a23f7b70a0385b043fc5ff',
    'wdisppop0014tozs2021': '47c6bdaf148360b6335d96dc560587a8105e3bca8ec54d89b746d2e895584893',
    'wdisppop0014tozs2022': '92439c5a84120bab54d656c8b72920e293c24b2690cc08a80bf34b6d5dd97fd9',
    'wdisppop1564tozs2019': '0999942ad99d9518dd01f55330f928c0530f004a1b55bb4c087344bf10fad505',
    'wdisppop1564tozs2020': 'c4115feea173f1a4342d921e7245a354bd630f346343e47d81559cfb361f5376',
    'wdisppop1564tozs2021': '9f4a97c0b29bfea69c9e7ee5629f7efd4686faca281bbb2380b24d7151f70ac0',
    'wdisppop1564tozs2022': '91a77c53c2d2e8cefae7abc6954ff94cbb180d4f639081c4503c87c5398834f0',
    'wdispurbtotlinzs2019': 'b1965aecc9a73c7821f7f8dc92e98a879817f4e19fa20970cefeab355e2bd158',
    'wdispurbtotlinzs2020': 'ca62c467cc9a044184368cc95cb77a20817913c84921b9e26c795ca4a2eb80e3',
    'wdispurbtotlinzs2021': '30c5f0be11a4697c45b339277ad0f55132d7fb9e7cfe21e40cf1aed6fbe6f944',
    'wdispurbtotlinzs2022': 'c7ab0c2c21f9f69be408612cbb27ef51575d315fed5ee3d1ea2a9597d64d520f',
    'wdisprurtotlzs2019': '5dbe5423c999ca2e327fec0a56c2dfaa9dbcda31cf6066d98f628684c294ed75',
    'wdisprurtotlzs2020': 'd5f960b09fe62fc2d885e7325972a28d851412898010adb46b137e1561869c07',
    'wdisprurtotlzs2021': '8ff4099c98620c26de36bb7650b5e9b393df4ea65df7b37558a5205e5d335173',
    'wdisprurtotlzs2022': '7ab8fd8f75bbece14e725575926d2da6a1f33f8662f3b97e7fd324325f1d394d',
    'wdispurbtotl2019': '9cf4c52fc61f1d08488b12dd1ad54c56fbdb4c1f568f4264e4791e8cb937bf95',
    'wdispurbtotl2020': 'bd9ea67ba30a51c78a97f83bf846e50d060d36739eb1d7931677e3c8d7ffb16f',
    'wdispurbtotl2021': 'c1675c1ab213a323e5695b42388261eeab798b9e8b28f5e1d030c28b2dc171cb',
    'wdispurbtotl2022': '0f3dd023e42dc7200d251a5af0a000efa64439b12a813aa2ede1620f4ee38638',
    'wdisprurtotl2019': '825d64eaf788e9c4f915e356b385c2d84b87521babd6069deb65424b517dc4cd',
    'wdisprurtotl2020': '2ad8d3cccd0caddca5283333130a8860bef21f450d5b58fa3784171faf029b54',
    'wdisprurtotl2021': 'e03ec6f7d5a90be2e6d3f85a119f000f559da51ac23a586fcd50272395c79d77',
    'wdisprurtotl2022': '5682fba571c51dc63f4d44008304cacd468b65ec105a7c3d52973c872449d5d8',
    'wdispdynle00in2019': '42e5ba5d68141dd59413fce2651d07a18af9ec86351bc5fdae53c64630d913c4',
    'wdispdynle00in2020': '3f41f4fe7032322c7e204036f65a5cbd2efd379b1e8461b80295b4c50ada8688',
    'wdispdynle00in2021': '1ce93ad3324662f5056eb8518bfb13a79a68aff3d265724100b22227aa839aee',
    'wdispdynle00in2022': '14c556981966510d3e9af9ca186d316443575706c93e1e9f73950af2b7f4e676',
    'wdispdyncbrtin2019': 'b164f415e539bca07fef4eaede3e24e76872087df1769170935dbc4abca44633',
    'wdispdyncbrtin2020': '2146e21e55319345e88c09f930c821d35ebbb57d6d4ef5bc316e7be8220d513c',
    'wdispdyncbrtin2021': '41bdad80d17daa8ddac8d951f8fdb86d07002f869a15a8aa890123ff4da493b2',
    'wdispdyncbrtin2022': '8f679c0b086c44968c8e5d98d718da8c7c7ec3188b7d21a215dc9af05aadf229',
    'wdispdyncdrtin2019': 'f75c7d050eb760e80a03e4a09f4969d866f196578da59f1319e9390ea1689338',
    'wdispdyncdrtin2020': '48c35ca4a2dde8ea319c91677a1c032b369fc8673681572a3b2d7971eeb37b30',
    'wdispdyncdrtin2021': '258dfd023439131cf0865f3a09a75b9cb23c328aafe407682a0b8264cd949ac7',
    'wdispdyncdrtin2022': '9939054f7a2f99f85eeb145507209cf6d25172158c5901f276aeff3dc56902e1',
    'wdispdyntfrtin2019': '6c8249f9e1bc070f35c2f81ea2ea18a385f1cde30ed0504c00aa2d72216a6174',
    'wdispdyntfrtin2020': '704544d07ecb9c76317fc952ddc54bb39d3ac7779bd2e1a7c357fd90b126a087',
    'wdispdyntfrtin2021': 'f4ac68e284f8afbc69e88e6ba1c49ff56e171160728504f9d608d24ba2bfca73',
    'wdispdyntfrtin2022': 'eafe961c53e7d268379274bd2343bdba4c93b32e072531e2e79781ca9e6b539f',
    'wdienpopdnst2019': '0b07e65342dea1c69f10f75029a07d7f4c004431defb0a76702101917ef2b3cc',
    'wdienpopdnst2020': '1e32a53f9dc60c1cf76b1619ebbabcbd624e8b7ebe33970fcad9edf979e626ff',
    'wdienpopdnst2021': '1af19ab2ea82b93d01246aae26634aa80e0fe9d1a79da69eccb930bf4a163aba',
    'wdienpopdnst2022': '80caf3e103b022b29c98f3bc4191c19d50eb4ab89953ac502791c2f019e2b0d0',
    'wdiaglndagrizs2019': 'c9ef886ed0d22c6f2229976e615cfb3208f8a38c577c1f38f97a4ac0b5bde15c',
    'wdiaglndagrizs2020': '9d811c24904cc798f169e5b1aafe29bc7a9c0cb3bcc5929bf46f1d3ce9fa8ec2',
    'wdiaglndagrizs2021': 'd38d5ce93e7a33acc97d45d629cf779799d02a1cc4ec629d835ace4a944fbb62',
    'wdiaglndagrizs2022': 'aa69b47de5530c847f399a26688b1182335298dd876931e1dc4bf04c3c33e503',
    'wdiaglndcropzs2019': 'e0d9ef00367406a24e55df147d255b2acaab07b3f0fc6b7f328581639402ebbc',
    'wdiaglndcropzs2020': '8d4fd4621e71c8afddfc0776839e4c0b06a9bb545548e0d09d40ae63b0e6340b',
    'wdiaglndcropzs2021': 'f839e29891d2725f2f847a79767487fd41d1f6bd476873a8798daa1ffef06de3',
    'wdiaglndcropzs2022': '423a540409a5f1c6c2f942fb6eef33760597c78413becdc49d02cc69dfcece71',
    'wdiaglndagrik22019': '0dc159cdd9bde9144ee3e456c27168ab8421ac21df2f14fcebd436d4b2847986',
    'wdiaglndagrik22020': 'e890686def1eae1b57b0686f14e9f31a99fa1975d14a7cef6f205618a731e50e',
    'wdiaglndagrik22021': '14d8348bd8c973ea8bea7ffa61962b30ea8da0c9a1a8193ba4be4e86d43cfc77',
    'wdiaglndagrik22022': '1a9aef0b7c860c334f414785c6efb056952773cf1371a9d457b5f08b1f65626f',
    'wdiaglndfrstk22019': '3be56ac4d7c1be9b566a7d542aca2e915c75126ba0eb669f20aa6e573799b548',
    'wdiaglndfrstk22020': '27d8a028bad8c7af6ed6f4b953ee5d742119c7cc0195f49c3da0b20357fb2f48',
    'wdiaglndfrstk22021': 'c061e23ab9498897ce1bf0fede4adbe68045e313a4b1fe7f604c926df29eafb4',
    'wdiaglndfrstk22022': 'b18995c3396936f0b207e60dfd5368c1baa19c62735a2b738c61441d8803468e',
    'wdiaglndarblhapc2019': 'c4c900f9a117db331ac5b5ee40d8cef09d88013f1e85e51eb64c07d1ec88b0e4',
    'wdiaglndarblhapc2020': '12f676d6bbfdf864cf2de4acd1e494062f2dfdc806c3ee495c8672511d3da080',
    'wdiaglndarblhapc2021': 'd1908d45c1831f20aea033c6c45ac5e7ac7046181440467a4c46285c5bbc748d',
    'wdiaglndarblhapc2022': '43509d0b7a49af176b3fb8cebd6470241448b612fa1dd039d955005c5173dd84',
    'wdiaglndarblha2019': '79f5e8154474469d44c4b3adb34227d997946ad7071b1d67dbe79688814cac83',
    'wdiaglndarblha2020': '6ee1c28dda35ec966f7207941a7cb384aa8027c2b98303db96eeb8d50ababc78',
    'wdiaglndarblha2021': '8f754d33ebb68b2a0c709ce79f6a7019a0dd05f581deb82a27318a29e32e7efe',
    'wdiaglndarblha2022': '8f61d21d13d18559ebd9d8227960177f927fa3fa3fa7cb98540d6e20f901e9c7',
    'wdiagyldcrelkg2019': 'a879dd5c73bf63488c79d90d1f9c4eb5ef243920e81a8eb03385f89f68ab2fd0',
    'wdiagyldcrelkg2020': 'a6c30201eda240d1265ae88f7dae6454e916030b0a47000c923cdabd2fe77097',
    'wdiagyldcrelkg2021': '24684808df70c09b8cc284b8b7b3cba40b3d926ce395b4dc73ea1eda16aa647d',
    'wdiagyldcrelkg2022': '7b2783579737e8a26aef58c8cc7e7adfae2d1f5457174d1ef4b2d384c817da05',
    'wdiagprdcrelmt2019': '8605da1e4786bb5856a0318871e15c4f2b0dd62614f3c1acc5b0d4a53e1c8059',
    'wdiagprdcrelmt2020': '023a05aa039a78bb0ae36d19720f1bbfa7cdd5d44cabecb628723bfdcdbafae3',
    'wdiagprdcrelmt2021': '209febbfbe0d8bbd735b37b1731944773e02e602884bbce79f0c76219ad885ac',
    'wdiagprdcrelmt2022': '8d0f87e73e3ccba83067f070c1224f378347be8b3d5fa69aab8ba6fb63e1cfbe',
    'wdiagsrftotlk22019': '3403075281dc3b4d6b56f983f43c45f04ef6aa6d4a4a4ae3b7afdfb3a0e9f565',
    'wdiagsrftotlk22020': 'd9b3ef60b1696db21414cb8e6e60eb9acb1e96df473250c838349c5485b0243e',
    'wdiagsrftotlk22021': '4dcc455f363edb37f88e04653547dac0aba7ae42a6f790394368e7ac3131e610',
    'wdiagsrftotlk22022': '3d9b63f258a73ec4e1afbd451b720b5092fff00f0aec8b52a4056b2a5c5b43c1',
    'wdiaglndtotlk22019': 'df40dfceb7d588d685cdde9eea82f1dc15f8684403e604f04873fb94a9af8a22',
    'wdiaglndtotlk22020': 'bd6e622cfeed4bb1df067a8694ade1e14c9cf4b3554ab348aa93af0f522adede',
    'wdiaglndtotlk22021': 'bd0832d1fdf2094ea87acf34a12ba1501098ce45baf93e9d18e28484a94f129e',
    'wdiaglndtotlk22022': '7bf2133e87d88dfa4dbba99d8ef21c7463cbaf3e388384d8228e50d73a4432b9',
    'wdiegelcaccszs2019': '10e750f631898d546b1272ec6c031ee38c82b9fcafee798baa0fd81519fb463f',
    'wdiegelcaccszs2020': '3230a5f777ebd60fcc37f6a0ef3af71a89d168536d15b89f148fb31c444e1f19',
    'wdiegelcaccszs2021': '7df802b807e1cd081ae2fda759913be4187b9c886b3ef84a12d3173efa10a312',
    'wdiegelcaccszs2022': 'fccf899366b9f1dcc2585a70872a84f7bff3bd6132e6054097c696c74c83b2fb',
    'wdienghgallpccear52019': '6c3410892182b5954269aa5ccb21a6d90c864bcbb580040743ca75028a857ec8',
    'wdienghgallpccear52020': 'fb8a742b3ea650b6f233b3b391b1dec39aa620b06f6d37436a722c58a7010e31',
    'wdienghgallpccear52021': '4709b000d95a54a32baa533b31a6de3ebff9afbd8b43fbd186726e85ed9d627a',
    'wdienghgallpccear52022': '1d4fa955370519c5d433386da2cfb915272d0afea2e1f01373a472b79aafd6d9',
    'wdienghgco2pccear52019': 'eabed976972d078c2b7113483abf6369b8aad05296d658dd562dc85949b8cc3c',
    'wdienghgco2pccear52020': '48b2e8ca3e6992f9a2c5069b4b1b35673288e8235c11e4439f03310cb22740aa',
    'wdienghgco2pccear52021': 'dbb4663773e656154fdab2eaea54242d5bf90dda47a61595001ce005d767d073',
    'wdienghgco2pccear52022': '5f3d8e4f7337395b8f1f581dd95f3959ce373706df32ffe8bd9085fd6ec73e29',
    'wdisppoptotl2018': '6d2e6d950022a3eaff4cb2e689e671862b86929230636e804fa788ed9f5cf8d9',
    'wdisppoptotl2023': '3b6cc3bb13492cb8125d10d6d7b2ebd4f9077fda599fcf9ff8bf416c896be3b2',
    'wdisppop65uptozs2018': '5a74d6579db5837335c7666b6884c3c2117467f9ea315f1f1fed4c09bd0b9662',
    'wdisppop65uptozs2023': 'bef1afa803ae2bdf70bb1507e4aa9da8c1030583a69d8554b0bb45a41e8d14ac',
    'wdisppop0014tozs2018': '1cd7ac3b6bce83e06931169cb3061119a1ed2ca9214f70ede0c16686fdf1ffaf',
    'wdisppop0014tozs2023': '41460228c7e911ba459d1f33dfbbc07b48e6bf477544ebb913f2955156614527',
    'wdisppop1564tozs2018': 'ef3e3725ddef47fbfdc36a6d894c89b7f8cf01764324727d3935f87549e1ae3e',
    'wdisppop1564tozs2023': '32aa8982fb021dde70b0f661ac4d1b81c633408c18132cf5803a29cf7ab56e19',
    'wdispurbtotlinzs2018': 'e7aa69d8ca519cd9b5707e643a5baccbf71def61d79860d1e91988c10c0ebf53',
    'wdispurbtotlinzs2023': '7a162c499212ee3f91bd96a1cb99dd5d55a5532495439bb3771270ccce3645d2',
    'wdisprurtotlzs2018': 'ddc052223956af1b3227dcf3138816dd216d139ecdbf2cd7061a1e334848f0d8',
    'wdisprurtotlzs2023': 'f83b97a76afaf7f336da1deb53e0fd23b11a30b67560cc8cc43682914ebafbc8',
    'wdispurbtotl2018': 'bc585810c623958e43c25b3bdf0b2b9e186dd6f513c046361f488c45276fd56a',
    'wdispurbtotl2023': '04a0dfad2bb56c9f62cd77e86fd6bad759578fc8b1d20d236e4b23451bba3564',
    'wdisprurtotl2018': '949f76fe73b5607baedb94833df3170fb86f567ff6b058c9667c5e01ddaaac6d',
    'wdisprurtotl2023': 'fd3a7e601a41e954f133c405e835950c41f90f49caf5a136f1441d91bbd9a83c',
    'wdispdynle00in2018': '08d8dde5b6aa83472c4e991777f63f9fdcbc885663d811f250ec5c6de2628e0d',
    'wdispdynle00in2023': '048deecfafc7d008914704dc89747ce6404ac535405b233813d5df33d66b0ff8',
    'wdispdyncbrtin2018': '48d4f11f8a161a2600806e2d8ea7fe81baff0a418deeee77b6211a5cf98952ad',
    'wdispdyncbrtin2023': 'e1aa7791d399efb8f056cdeef26cb2a76f8263d354c483cd219cd288aea21e3a',
    'wdispdyncdrtin2018': '9cb0bf1cc54f083cd5b9313690cb641c9ce110e320a63051a8fcc63de92dfc07',
    'wdispdyncdrtin2023': '1402ea35f1b8e2aecaf76144b451695bd96a02e20624a0ae7031b71cce6708a6',
    'wdispdyntfrtin2018': '74c76fdb8862428ea516fd7afbe112c23358792186e62ed080e824a2c2011ff8',
    'wdispdyntfrtin2023': '232eb04dd0675bedada2065f890d69bb7ea68ba21186b590d25a23055f0743a2',
    'wdienpopdnst2018': '2300c8caffc4a99464997883d848cc81d53b7c443350008d60f1848389d831e8',
    'wdienpopdnst2023': '9def006fe9d52956ea06df344b01d154373546a5a581ea72c11187d44bb22d47',
    'wdiaglndagrizs2018': 'aace3d41c248da571c789fa987952c1a0916af0db9f14ab387fce39a2ae8a715',
    'wdiaglndagrizs2023': 'aa9a9e82f879feb9823f863fe008c367ca52fbbd189f73c8e36ed1e813cd330e',
    'wdiaglndcropzs2018': '8d1ecd8ce61751550f3c7bf995c325d7e9c5af74504ef21d3b3fca960f846585',
    'wdiaglndcropzs2023': '72691ac64a6345ffc21099426643c93f2f6c41dec6ebe0ddc86a94f0382c0b19',
    'wdiaglndagrik22018': '641722a2a6b32b3d7c6d1a857fe3bf8d2f67c7073a3fd0ace99b6672a8e28e3d',
    'wdiaglndagrik22023': '2030e3fc0d80ea979cf8827e6d27f826ae0ea127c45fc28d727aff7773f6bb89',
    'wdiaglndfrstk22018': 'ba4d85bfaf3eb696488c977e29aaacf2462099c5a485d7f87439fa70f742a864',
    'wdiaglndfrstk22023': '4d6e58971296d2371acd32ffabec367aac28b62d8db24e5897a9b98fbad9b51b',
    'wdiaglndarblhapc2018': '1d01e95663fd0cc533587e85344109f2c6b8c6d372232e13bdddbed9d62be139',
    'wdiaglndarblhapc2023': '6230a1a73cdac36d7f92e62be4f0026c72539cf3362131e63fd3d5c9055cd2a8',
    'wdiaglndarblha2018': '4c7b98f5d8196f0c5c86661024a128a8270b0a87132214b234f0e8b71d67ac53',
    'wdiaglndarblha2023': 'c7bed7dcab5aaabdc8484b37f9382523f0d037ea3ccba64e1b623e3e90b4cc89',
    'wdiagyldcrelkg2018': '1d2cd3b5acc0461c963ae3fb77dc134757862c6284921e6a5141a82bab441de0',
    'wdiagyldcrelkg2023': '5abcd64545d8496e7433f618ff2518541fe31dccb5c693606ab4474d66980169',
    'wdiagprdcrelmt2018': '9e9eb008a2a3cbce52216fac0584db6041c3429d69d258e7e8a92504971458eb',
    'wdiagprdcrelmt2023': '78ce839e0131d7a97919040f710fb02493bb820fef602f9499811812b134146e',
    'wdiagsrftotlk22018': '1e5e8b0acfbdc8f2dc52c2d0748e4b59d5702983a557d6d50ee7ebb3d9faf44c',
    'wdiagsrftotlk22023': '7954aba114c5dfb31ba0b0b1fc43d892331d50d0800c08d76bc2af2e4a6c28c9',
    'wdiaglndtotlk22018': 'c8d93e09c66fcf0b3294440e4d99544654b149f8727a581e14a0640f1384e830',
    'wdiaglndtotlk22023': 'c3575c94658a8b3dcad06c77cb62825c259afb80e9a9a8061f1e1c5850c4c974',
    'wdiegelcaccszs2018': '45f4fad74fa831c92eda6d50378bee170a7615825b0969704e3b3dd8634dea2e',
    'wdiegelcaccszs2023': '789b2d8daec1b533e202b4380349e6b8be0e259ec92b1cd4a8a0009a1672ebb2',
    'wdienghgallpccear52018': '32f71402a19480eadb8ce5a9f9ec86aa3013d5d479b3511323b61685f5fa61ea',
    'wdienghgallpccear52023': 'd58397ddd7e3fac05bedd3a454b52fe5531a25d2f75fd3960c664878fbc49cda',
    'wdienghgco2pccear52018': '9a4bbd694fde32f9174f44fbbe4a2aa43f3162216d77816d56a49b13a71d514e',
    'wdienghgco2pccear52023': '72e0b9cb76fda6cfd744ce7a02a88d681f93c5a4821969de3a17753b26e455fd',
}
# END generated source pins

def tw_module():
    if __package__:
        from . import local_tw
    else:
        import local_tw
    return local_tw

def read_bytes(file):
    data = file.read(MAX+1)
    if not data or len(data)>MAX:
        raise ValueError('資料為空或超過 8 MiB。')
    return data

def download(name):
    with urlopen(SAMPLES[name][0],timeout=55) as response:
        if response.status!=200 or urlsplit(response.geturl()).scheme!='https' or urlsplit(response.geturl()).hostname!=urlsplit(SAMPLES[name][0]).hostname:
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
    if scope not in ('county','world','town'):raise ValueError('地區須為臺灣縣市、鄉鎮市區或世界經濟體。')
    if not re.fullmatch(r'[1-9][0-9]{3}',year):raise ValueError('年份須用四位西元年。')
    if any(not s.strip() or s.strip()[0] in '=+-@' or re.search(r'[\x00-\x1f]',s) for s in meta):
        raise ValueError('欄位空白或含不安全文字。')
    link=urlsplit(url)
    if link.scheme!='https' or not link.hostname or link.username or link.password or re.search(r'\s',url):
        raise ValueError('來源網址須為不含帳號的 HTTPS 網址。')
    if kind not in ('百分比','強度','總量') or (kind=='百分比')!=(unit=='%') or (kind!='百分比' and re.search('[%％]',unit)):
        raise ValueError('百分比只用 %，其他類型請核對單位。')
    places=tw_module().TOWNS if scope=='town' else COUNTIES if scope=='county' else WORLD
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
    world=name.startswith(('world','forest','wdi'))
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
    elif name.startswith('twlocal'):
        pairs=tw_module().pairs(name,raw)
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
    result=canonical(pairs,meta,'world' if world else 'town' if name.startswith('twlocal') else 'county')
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
