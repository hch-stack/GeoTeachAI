# 地理教學 AI · GeoTeachAI

**[開啟線上工具](https://hch-stack.github.io/GeoTeachAI/)** · [瀏覽 1,409 張資料卡](https://hch-stack.github.io/GeoTeachAI/directory.html) · [AI 入口](https://hch-stack.github.io/GeoTeachAI/ai.html) · [下載工具](https://github.com/hch-stack/GeoTeachAI/raw/refs/heads/main/GeoTeachAI.html)

### 點一下即可畫圖

- [臺中市 29 區高齡人口比例地圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=map) · [前五區長條圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=bar) · [戶籍人口與高齡人口散布圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=scatter)
- [巴西 2022 年普查人口前五州](https://hch-stack.github.io/GeoTeachAI/?id=R3901&year=2022&chart=bar) · [日本與韓國總人口](https://hch-stack.github.io/GeoTeachAI/?id=C03&year=2022&chart=bar)
- [全部製圖連結](routes.json) · [30 份 CSV 快照](samples) · [教師目錄](catalog.csv)

開啟指定連結後由瀏覽器執行 Python，首次需連線載入 Pyodide。完成後可下載 SVG。自備兩欄資料請在工具選「自備兩欄資料」，貼上含欄名與單位的 CSV 並填寫出處，可畫長條圖、折線圖或散布圖。請勿貼個資。自備內容不會放進分享網址。

### 複製這段給 AI

> 請先讀 https://hch-stack.github.io/GeoTeachAI/ai.html ，查核資料卡、原始機關、時間和單位。需要製圖時請用 Python，無法執行請從 https://hch-stack.github.io/GeoTeachAI/routes.json 原樣提供符合的製圖網址。資料不足請明說，不要猜。我的問題是臺中市哪些區高齡人口比例較高？

若 AI 讀不到網頁，請用線上工具搜尋主題，按「複製給 AI」，再補上問題。也能直接貼 [純文字入口](start.txt) 的內容。[完整索引](index.json) 含 11 類來源線索。1,409 筆線索中有 30 份固定快照，另有巴西官方即時取值。快照並非獨立來源，請保留 CSV 完整署名、限制與授權。

### 臺中市教學地圖

人口資料來自[內政部戶政司 77132](https://data.gov.tw/dataset/77132) 2025 年底戶籍人口。界線來自[內政部地政司](https://www.land.moi.gov.tw/chhtml/content/68?mcid=3224&qitem=1) [資料集 130549](https://data.gov.tw/dataset/130549) 2025-10-31 村里界，依鄉鎮市區合併、簡化共邊、投影到 TWD97 / TM2 121，再依完整名稱配對。適用[政府資料開放授權條款第 1 版](https://data.gov.tw/license)。兩個時間點相差兩個月，教學示意不能用於測量。色階以未捨入的百分比為準，分界 15、18、21、24 為本圖教學設定，並非官方分類。

### 更多資料

[板塊邊界](cards/N36C.txt) · [全新世火山](cards/N36D.txt) · [冰川質量平衡](cards/N36F.txt) · [洋流](cards/M-08.txt) · [回報問題](https://github.com/hch-stack/GeoTeachAI/issues/new)

若 C49 的網頁開啟緩慢，可改讀[政府資料集 77132 的官方查詢入口](https://data.gov.tw/api/v2/rest/dataset/77132)。這裡列出各月下載資源。請選定同一個月，按行政區加總村里人口，再以 65 歲以上人口除以總人口。不要直接平均各里的比例。

## 試試其他問題

| 想探究的問題 | 先看哪裡 |
| --- | --- |
| 如何比較兩年的人口密度？ | [臺灣地方](sources/taiwan.json) 的 T3801 |
| 同一次地震，兩個機構為什麼會報出不同的深度？ | [臺灣地方](sources/taiwan.json) 的 P3901 |
| 巴西各州的人口分布有何差異？ | [人口與聚落](sources/people.json) 的 R3901 |
| 如何將一年的日流量整理成月平均？ | [海洋與水文](sources/water.json) 的 N3805 |

## 資料範圍與查證

本版提供 1,409 筆查找線索，按標題初步分類。同一來源可能對應好幾個問題。索引本身沒有觀測值。另附30 份固定統計快照，請保留各 CSV 所列的完整署名、授權及限制。快照與原站同源。本庫未保證所有連結均可直接下載、持續免費或允許轉載。遇到機關改版、登入要求或授權不明，請查閱原站規定。

AI 請先讀 [取用說明](AI.md)。歡迎參考 [共同維護方式](CONTRIBUTING.md) 協助勘誤。
