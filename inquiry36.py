"""Derive AI handouts from existing verified observations only."""
from pathlib import Path
import json

CLIMATE='每日平均降水（毫米／日）乘當月平均日數（2 月 28.24 日）才是圖上估計月雨量（毫米）。溫度維持 °C。比較日均差請直接相減。'

def units(p, r):
    k=p['card']
    chart=r['params']['chart']
    raw=p['unit']
    calc=plot=raw
    if chart=='climate':
        calc=CLIMATE
        plot='平均氣溫 °C、估計月雨量 mm'
    elif k in ('C49','C08'):
        raw='人'
        if chart in ('bar','map'):
            calc='同區高齡人數÷總人數×100，合併時先加總人數'
            plot='%'
        else:
            calc=plot='人'
    elif k=='T36114':
        calc='戶籍人口（人）÷面積（平方公里）'
        plot='人／平方公里'
    elif k.startswith('FARM'):
        calc=plot='公頃' if '面積' in r['params']['metric'] else '公斤'
    elif chart=='coordinates':
        calc=plot='經度、緯度（度）'
    elif chart=='radius':
        calc=plot='震央距離 km'
    elif chart=='line' and k.startswith('RG'):
        calc=plot=r['title'].split('｜')[-1]
    return dict(raw=raw,calculation=calc,display=plot)

def handout(site):
    areas=json.loads(Path('spatial/areas35.json').read_text())
    lines=['GeoTeachAI 空間探究｜先用本頁逐列重算，列出選樣、分母、缺值、來源與限制。區分自行重算、本站摘要及已查原站。未實際執行 Python 請原樣附對應網址，不可說已畫圖。',
           '無法開下一頁就用下表。若內容截斷，請老師於「交給我的 AI」下載探究包貼上。缺值不補零。',CLIMATE,
           '行政區土地覆蓋｜2021 ESA WorldCover，內政部簡化界線（2025），各類格數÷有效格×100%。全市抽樣不能當精確面積，勿以中區代表全市。開啟後按「統計土地覆蓋」。',
           areas[0]['credit']]
    for a in areas:
        assert sum(x['count'] for x in a['classes'])==a['valid']
        names=' '.join(f"{x['label']}{x['count']}格({100*x['count']/a['valid']:.4f}%)" for x in a['classes'])
        lines.extend([f"{a['area']} {a['method']} 有效{a['valid']} 缺{a['missing']} {names}",a['reproduce']])
    lines+=['世界樣點｜按距離分兩組，比較中位數。排除 ZS01（水利署，河網不同）、ZS31（距離缺值）。可改門檻，等於門檻歸近組，逐組列出所有 ZS 編號再算。',*Path('spatial/points35.txt').read_text().splitlines(),
            '兩組比較圖（請直接印出完整網址，勿只給標題。預設100公里，網址 km 可改為1至499整數） '+site+'spatial/groups36.html?km=100',
            '格數與百分比不可混用。樣點的坡度用度、距離用公里、黏土用百分比，分組圖沿用原單位。非隨機樣點，勿推因果。']
    Path('spatial/inquiry36.txt').write_text('\n'.join(lines)+'\n')
    return lines
