# 地理教學 AI · GeoTeachAI

查來源、複製給 AI，或用瀏覽器畫圖。免申請帳號。

**[下載查詢與 Python 製圖工具](https://github.com/hch-stack/GeoTeachAI/raw/refs/heads/main/GeoTeachAI.html)**　·　[教師目錄](catalog.csv)　·　[AI 純文字入口](https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/start.txt)　·　[完整索引](index.json)

### 老師怎麼用？

1. 下載上方 HTML，存檔後用電腦瀏覽器開啟。搜尋地名或主題，按「複製給 AI」，再補上自己的問題。手機若只顯示預覽，請直接複製下方資料卡文字。
2. 只想貼網址給 Gemini 或 ChatGPT？請複製這段並改掉最後一句。若 AI 讀不到，改貼資料卡全文，或附下方 CSV。

> 請從 https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/start.txt 尋找資料，列出資料卡編號、機關、年份、單位與原始網址。查不到請說明，勿猜測。請用 Python 製圖，若不能執行請告訴我如何使用下載工具。我的問題是臺中市哪些區高齡人口比例較高？

3. 自行畫圖時，在工具下半部選主題，按「開始製圖」再下載 SVG。需要網路載入 Python。上方查詢與下方製圖可以分別選擇。圖表限下列四題。

|資料卡|取用方式與範圍|
|---|---|
|[C49 臺中高齡人口](cards/C49.txt)|[下載 CSV](https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/samples/C49.csv) · 2025 年底 29 區，65 歲以上戶籍人數除以同區總人數。圖列前五區。|
|[C03 日韓人口](cards/C03.txt)|[下載 CSV](https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/samples/C03.csv) · 2022 年年中估計|
|[C04 南亞人口密度](cards/C04.txt)|[下載 CSV](https://raw.githubusercontent.com/hch-stack/GeoTeachAI/main/samples/C04.csv) · 2022 年印度、孟加拉、巴基斯坦|
|[R3901 巴西人口普查](cards/R3901.txt)|[IBGE 官方 JSON](https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades=N3%5Ball%5D) · 2022 年 26 州及聯邦區。連線失敗可手動另存再選檔。工具核對已查版本後，列出人口前五州。|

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

本版提供 1,409 筆查找線索，按標題初步分類。同一來源可能對應好幾個問題。索引本身沒有觀測值。另附三份固定統計快照，請保留各 CSV 所列的完整署名、授權及限制。快照與原站同源。本庫未保證所有連結均可直接下載、持續免費或允許轉載。遇到機關改版、登入要求或授權不明，請查閱原站規定。

AI 請先讀 [取用說明](AI.md)。歡迎參考 [共同維護方式](CONTRIBUTING.md) 協助勘誤。
