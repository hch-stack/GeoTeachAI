"""python world/extract.py WDI_CSV.zip  (World Bank, https://databank.worldbank.org/data/download/WDI_CSV.zip)."""
import csv,zipfile,io,json,sys,hashlib,re,math,collections
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1])
def rows(name):
    return csv.DictReader(io.TextIOWrapper(z.open(name+'.csv'),encoding='utf-8-sig'))
def output(name,data):
    Path(name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
countries={r['Country Code']:r['Table Name'] for r in rows('WDICountry') if r['Region'].strip()}
meta={r['Series Code']:r for r in rows('WDISeries') if r['License Type']=='CC BY-4.0' and r['Periodicity']=='Annual' and r['Source'].strip()}
zh=dict(zip('Economic_Policy_&_Debt Health Social_Protection_&_Labor Education Private_Sector_&_Trade Environment Public_Sector Financial_Sector Infrastructure Trade Poverty Gender Policy_&_institutions'.replace('_','~').split(), '經濟與債務 人口與健康 勞動與社會保障 教育 企業與貿易 環境與資源 公共部門 金融 基礎設施 貿易 貧窮 性別 制度'.split()))
years='1990 1995 2000 2005 2010 2015 2018 2019 2020 2021 2022 2023 2024 2025'.split()
bucket=collections.defaultdict(list)
for r in rows('WDICSV'):
    k=r['Indicator Code']
    iso=r['Country Code']
    if k not in meta or iso not in countries or k.startswith('SP.DYN.LE00'):continue
    if r['Indicator Name'].strip()!=meta[k]['Indicator Name'].strip():continue
    vals=[r[y].strip() or None for y in years]
    assert all(v is None or math.isfinite(float(v)) for v in vals)
    if any(vals):bucket[k].append([iso,*vals])
index=[]
for k,tab in sorted(bucket.items()):
    m=meta[k]
    assert re.fullmatch('[A-Za-z0-9._-]+',k)
    assert len(tab)==len({r[0] for r in tab})
    good=[i for i in range(1,len(years)+1) if sum(r[i]!=None for r in tab)>=30]
    if len(good)<2:continue
    key='WB-'+k
    stamp=[years[i-1] for i in good]
    mat=[[r[0]]+[r[i] for i in good] for r in sorted(tab) if any(r[i] for i in good)]
    en=m['Indicator Name']
    group=zh[m['Topic'].split(':')[0].replace(' ','~')]
    unit=m['Unit of measure'].strip() or en
    obj=dict(id=key,title=group+'｜'+en,region='世界',period='、'.join(stamp),unit=unit,
             source='https://data.worldbank.org/indicator/'+k,license='World Bank WDI · CC BY 4.0',limit='間隔年份摘錄，空白為缺值。各年覆蓋可能不同，請查原始定義與國別註記。',count=len(mat),
             csv='world/'+key+'.csv',json='world/'+key+'.json',topic=group,code=k)
    index.append(obj)
    with open(obj['csv'],'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['economy',*stamp]);w.writerows(mat)
    output(obj['json'],dict(**obj,credit=m['Source'],definition=m['Long definition'] or m['Short definition'],limitations=m['Limitations and exceptions'],fields=['economy',*stamp],rows=mat))
output('world/index.json',index)
output('world/economies.json',countries)
output('world/provenance.json',dict(source='https://databank.worldbank.org/data/download/WDI_CSV.zip',sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),release=list(z.getinfo('WDICSV.csv').date_time[:3]),credit='World Bank WDI and upstream providers listed in credit. Selected benchmark years and economies, no aggregates.',terms='https://creativecommons.org/licenses/by/4.0/',excluded='Non CC BY, non-annual, no source, fewer than two years with 30 economies, SP.DYN.LE00* pending review.'))
print(len(index))
