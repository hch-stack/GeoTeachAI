"""Publish one structured set of evidence for readers and programs."""
import json
from html import escape
from pathlib import Path

def publish(site):
    root=Path('inquiry')
    topics=json.loads((root/'index.json').read_text())
    policy='先核對地區、時間、指標、單位與原始提供者。找到網址後實際讀值，列出缺漏。第二來源若轉載同一調查，只算同源核對。不同定義不得取平均。數值不合時並列原值、版本與差額，無法判斷就保留問題。製圖請使用 Python。'
    lines=[policy]
    body=['''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>地理探究資料｜GeoTeachAI</title><style>
    body{font:17px/1.8 system-ui;background:#f6f8f2;color:#1c3c30;max-width:840px;margin:auto;padding:4vw}a{color:#185f57;text-underline-offset:4px}details{padding:16px;background:white;border-radius:12px;margin:12px 0}summary{cursor:pointer;font-weight:bold}p{overflow-wrap:anywhere}img{width:100%}a{display:inline-block;margin-right:1em}h1{line-height:1.2}small{color:#57655c}</style><a href="../index.html">地理教學 AI</a><small>HgeoH</small><h1>從地理問題找資料</h1><p>點開主題，先看資料能回答什麼，再下載表格或圖片。要交給 AI，請複製下方的文字目錄網址。</p><a href="guide.txt">文字目錄</a><a href="index.json">程式用目錄</a><a href="#global">世界銀行跨年查詢</a>''']
    for i,d in enumerate(topics):
        if i==14:body.append('<h2 id="global">世界銀行跨年查詢</h2>')
        section=[d['topic'],d['finding'],d['method'],d['check'],*d['files'],*d['sources'],d['terms']]
        lines.extend(['',*section])
        (root/f'{i+1}.txt').write_text('\n'.join([policy,*section])+'\n')
        body.append(f'<details><summary>{escape(d["topic"])}</summary><p>{escape(d["finding"])}</p><p>{escape(d["method"])}</p>')
        for url in d['files']:
            f=url.split('/')[-1]
            if f.endswith('.png'):body.append(f'<img src="{f}" loading="lazy" alt="{escape(d["topic"])}">')
            body.append(f'<a download href="{f}">下載 {f}</a>')
        body.append(f'<p><strong>如何查證</strong>　{escape(d["check"])}</p><a href="{i+1}.txt">交給 AI 的文字</a>')
        for j,url in enumerate(d['sources']):
            body.append(f'<a href="{escape(url)}">來源 {j+1} · {escape(url.split("/")[2])}</a>')
        body.append(f'<p><small>{escape(d["terms"])}</small></p></details>')
    (root/'guide.txt').write_text('\n'.join(lines)+'\n')
    (root/'index.html').write_text('\n'.join(body+['</html>']))
