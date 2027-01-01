"""Bilingual WDI display labels. Keep original data, identifiers and URLs intact."""
import csv
from pathlib import Path

NOTES = {
    'AG.LND.PRCP.MM':'長期平均值。年份欄不能用來推論某年實際降水量或降水趨勢。',
    'SP.DYN.CBRT.IN':'每千名人口的年出生數。比較少子化時也要考慮育齡人口結構。',
    'SP.DYN.TFRT.IN':'按各年齡別生育率推估每名女性一生生育的子女數，單位為人，不是百分比。',
    'SP.POP.65UP.TO.ZS':'分母是總人口。比較兩年占比的差距時，用百分點表示。',
    'SP.POP.65UP.TO':'這是人數。比較高齡化程度請查 SP.POP.65UP.TO.ZS。',
    'SP.POP.DPND.OL':'分母為 15–64 歲人口，與高齡人口占總人口的比例不同。',
    'SP.URB.TOTL.IN.ZS':'各經濟體對都市的定義可能不同，跨國比較前請核對原站說明。',
    'NY.GDP.PCAP.CD':'以當年美元計價，跨年差異受物價與匯率影響。',
    'SI.POV.GINI':'世界銀行使用 0 至 100 的尺度。與 0 至 1 的吉尼係數比較前請先換算。',
    'EN.POP.DNST':'分母為陸地面積，不能由全國平均值推論各地人口分布均勻。',
}

def read_labels():
    labels={}
    with Path('wdi-zh.tsv').open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            code=row.pop('code')
            key='WB-'+code
            if key in labels or not all(row.values()):
                raise ValueError('重複或缺欄 '+key)
            if code in NOTES:
                row['note']=NOTES[code]
            labels[key]=row
    return labels

LABELS=read_labels()

def localize(rows):
    for row in rows:
        if row[0] in LABELS:
            z=LABELS[row[0]]
            row[4]=' '.join([row[4],row[3],row[6],z['keywords']])
            row[3],row[6]=z['zh'],''
