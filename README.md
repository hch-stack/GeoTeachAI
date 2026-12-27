<img src="logo.svg" width="88" alt="GeoTeachAI">

[全站分層短目錄](guide/start.txt) · [自然地理統計](spatial/nature.txt) · [四個地震測網](review/waveforms.txt) · [衛星實際取樣日比對](review/sensors.txt)

[用瀏覽器畫地震與火山地圖](https://hch-stack.github.io/GeoTeachAI/spatial/lab.html) · [28 組統計與製圖連結](https://hch-stack.github.io/GeoTeachAI/spatial/summary.txt) · [獨立觀測案例](review/independent.md)

選事件、時段與距離就能先看比例。按「用 Python 畫地圖」，瀏覽器會依逐筆距離重新分類。結果一致才可下載。若 AI 引用預先統計，應註明使用本站結果，附上同條件連結。資料維護者執行 `python build.py` 可由原圖層重算球面距離。

[主題文字目錄](https://hch-stack.github.io/GeoTeachAI/lite/index.json) · [世界銀行跨年資料](https://hch-stack.github.io/GeoTeachAI/lite/world-series.txt) · [精簡製圖程式](https://hch-stack.github.io/GeoTeachAI/draw.py) 搭配 [chart.py](https://hch-stack.github.io/GeoTeachAI/chart.py)

教師先貼 https://hch-stack.github.io/GeoTeachAI/ready.txt 和問題。若無法在對話畫圖，請 AI 提供相符的畫圖連結。
[純文字製圖入口](https://hch-stack.github.io/GeoTeachAI/ready.txt)

[AI 製圖入口](https://hch-stack.github.io/GeoTeachAI/api/ready.json) · [永久資料規範](https://github.com/hch-stack/GeoTeachAI/blob/main/AI-READY.md) · [Python 程式](https://hch-stack.github.io/GeoTeachAI/geoteach.py)

先讀入口的 topics，再選相符的 packet。查核年期與單位，依 routes 的 number 用 Python 出圖。無法執行時原樣提供對應的 url。

[2025 臺灣八種作物地圖](https://hch-stack.github.io/GeoTeachAI/crops.html) · [含界線資料包目錄](https://hch-stack.github.io/GeoTeachAI/api/crops.json) · [報表差異](https://hch-stack.github.io/GeoTeachAI/api/crop-audit.json)

# 地理教學 AI · GeoTeachAI

[臺灣農業資料](https://hch-stack.github.io/GeoTeachAI/agriculture.html) · [農情查詢 AI 目錄](https://hch-stack.github.io/GeoTeachAI/api/agriculture.json)

臺灣農業先按 groups.task 選資料。農糧署農情報告資源網提供作物、稻作與縣市、鄉鎮查詢。先核對期作與作物代碼，依 example 讀取原站報表。無法送出表單時請老師下載，不把查詢頁當數值。先讀 warning，勿混用合計有差異的表格。

作者 **HgeoH**　·　[交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)

[推薦資料](https://hch-stack.github.io/GeoTeachAI/participate.html?type=suggest) · [回報錯誤或更正](https://forms.gle/mjpzQpvxg2ZSvfqYA) · [共同維護與審查制度](CONTRIBUTING.md)

**[開啟線上工具](https://hch-stack.github.io/GeoTeachAI/)** · [瀏覽 1,539 張資料卡](https://hch-stack.github.io/GeoTeachAI/directory.html) · [AI 入口](https://hch-stack.github.io/GeoTeachAI/ai.html) · [下載工具](https://github.com/hch-stack/GeoTeachAI/raw/refs/heads/main/GeoTeachAI.html)

### 依主題找資料來源

[外部來源選單](https://hch-stack.github.io/GeoTeachAI/external.html) · [AI 分頁目錄](https://hch-stack.github.io/GeoTeachAI/api/discovery.json) · [主機名與卡號對照](https://hch-stack.github.io/GeoTeachAI/api/discovery/hosts.json)

先按主題選頁，每頁最多 32 張卡。不同主機或 API 可能屬於同一上游。網站可開啟不代表可自由轉載或已取得所有資料。

### 直接讀取數值

[完整表格目錄](https://hch-stack.github.io/GeoTeachAI/api/tables.json) 收錄 393 份 CSV 快照。依標題與期間開啟 packet，檢查 fields、rows、count 和 source，再用 routes 選擇圖表。只看目錄無法查證原始數值。

巴西 2022 年普查 R3901 須[另查 IBGE 原始資料](https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades=N3%5Ball%5D)。第一個入口失效時請讀[同機構 SIDRA 備援](https://apisidra.ibge.gov.br/values/t/4714/n3/all/v/93/p/2022)，跳過欄名列，依 D1C 核對 27 個單位並加總 V，州排名排除 53。若仍無法讀取，請加總[已核對版本的五組小計](https://hch-stack.github.io/GeoTeachAI/api/R3901-summary.json)並說明限制。可查看[既有 Python 長條圖](https://hch-stack.github.io/GeoTeachAI/R3901.svg)。不可宣稱已逐筆取得原始值或親自執行 Python。

### [交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)

1. 按「人口老化」，或從資料卡按「帶入這份表格，交給我的 AI」，寫下問題，選擇圖表。核對地區、年份和筆數，再選學段。未選任何資料時，提問不含數值。
2. 按「複製給我的 AI」並貼到自己的 AI。已選資料會附上數值，AI 無須連網就能讀表。文字太長可上傳「完整提問檔」。不要輸入學生個資。
3. 比對 AI 回覆的筆數和第一筆資料。AI 無法執行 Python 時，開啟製圖連結或按「直接用瀏覽器畫圖」，連網等候地圖出現，再按「下載圖表 SVG」。
4. 外部程式可從[地圖目錄](https://hch-stack.github.io/GeoTeachAI/api/maps.json)選取 packet，讀取欄名、篩選後的數值及計算方式。界線另由 boundary 提供，格式為專用繪圖座標。詳見[取用說明](START.md)。

### 先選用途

- [教師資料目錄](https://hch-stack.github.io/GeoTeachAI/directory.html) 有 11 個主題，可用地名、指標及用途篩選 1,539 張卡。1,145 張只列來源，393 張有固定 CSV，1 張查詢巴西官方服務。卡片數不等於獨立機構數。
- [可製圖清單](https://hch-stack.github.io/GeoTeachAI/charts.html) 可選年份、尺度或圖種。點選後由瀏覽器執行 Python，首次需連線載入 Pyodide。完成後可下載 SVG。
- [自備 Excel 或 CSV](https://hch-stack.github.io/GeoTeachAI/?custom=1) 限 2 MB、500 筆、30 欄，取第一張工作表。日期建議改為年份，百分比轉為 0 至 100 數值。地圖須用 ISO 三碼或臺灣完整行政區名。請核對原始值、來源與期間。
- [AI 與程式入口](https://hch-stack.github.io/GeoTeachAI/ai.html) 提供主題、來源、欄位、原始連結及 [1,539 組可用設定](api/charts.json)。AI 若無法讀取網站，打開資料卡「複製給 AI」。本庫無付費 AI 服務。原站另有使用條款。
- 下載版 GeoTeachAI.html 保留第三輪功能，最新圖種及資料請使用線上版。

### 點一下即可畫圖

[世界高齡人口比例](https://hch-stack.github.io/GeoTeachAI/?id=C02&year=2022&chart=map&method=fixed) · [臺灣縣市地圖](https://hch-stack.github.io/GeoTeachAI/?id=C08&year=2025&chart=map&method=fixed&scale=county) · [全臺鄉鎮市區](https://hch-stack.github.io/GeoTeachAI/?id=C08&year=2025&chart=map&method=fixed&scale=town)

- [臺中市 29 區高齡人口比例地圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=map) · [前五區長條圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=bar) · [戶籍人口與高齡人口散布圖](https://hch-stack.github.io/GeoTeachAI/?id=C49&year=2025&chart=scatter)
- [巴西 2022 年普查人口前五州](https://hch-stack.github.io/GeoTeachAI/?id=R3901&year=2022&chart=bar) · [日本與韓國總人口](https://hch-stack.github.io/GeoTeachAI/?id=C03&year=2022&chart=bar)
### 界線與統計限制

- 世界圖採 [Natural Earth 1:50m Admin 0](https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_countries.zip) 公眾領域底圖，Equal Earth 等積投影，經簡化。242 個底圖單元不代表主權國家數。高齡占比 C02 世界銀行 WDI 2022 年 217 個經濟體中有 214 筆可依代碼上圖。CHI、GIB、XKX 保留在原表。法國與挪威按 ADM0_A3 配對。政治邊界依圖源，僅供教學。
- 臺灣縣市、鄉鎮市區沿用下列內政部地政司界線與政府開放授權。主圖省略部分遠離島。C08 年底 368 區戶籍資料依完整地名配對。縣市比例先加總分子分母。C41、C42 早期人口套疊 2025 年界線，僅作同名縣市概覽。
- NASA POWER 2001–2025 格網平均，月降水量以每日平均乘每月平均天數估算。USGS 顯著事件清單固定取樣，按事件代碼去重，半徑為地球球面直線大圓距離，含邊界但不含中心事件。各資料的版本、授權、原供稿方與使用限制見對應 CSV。
- 可用的圖種依資料而定。人口金字塔需自備年齡組、男性與女性人數。自備分級設色圖使用百分比，比例符號圖用人數，圓面積與人數成正比。

### 複製這段給 AI

> 請先讀 https://hch-stack.github.io/GeoTeachAI/ai.html ，查核資料卡、原始機關、時間和單位。需要製圖時請用 Python，無法執行請從 https://hch-stack.github.io/GeoTeachAI/api/charts.json 原樣提供符合的製圖網址。資料不足請明說，不要猜。我的問題是臺中市哪些區高齡人口比例較高？

若 AI 讀不到網頁，請用線上工具搜尋主題，按「複製給 AI」，再補上問題。也能直接貼 [純文字入口](start.txt) 的內容。[完整索引](index.json) 含 11 類來源線索。1,539 筆線索中有 393 份固定快照，另有巴西官方即時取值。快照並非獨立來源，請保留 CSV 完整署名、限制與授權。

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

本版提供 1,539 筆查找線索，按標題初步分類。同一來源可能對應好幾個問題。索引本身沒有觀測值。另附 393 份固定統計快照，請保留各 CSV 所列的完整署名、授權及限制。快照與原站同源。本庫未保證所有連結均可直接下載、持續免費或允許轉載。遇到機關改版、登入要求或授權不明，請查閱原站規定。

AI 請先讀 [取用說明](AI.md)。歡迎參考 [共同維護方式](CONTRIBUTING.md) 協助勘誤。

### 世界指標與分區資料

- [比較年份與來源](https://hch-stack.github.io/GeoTeachAI/compare.html) · [界線、遙測、歷史圖與 WMTS](https://hch-stack.github.io/GeoTeachAI/atlas.html) · [單頁摘要](https://hch-stack.github.io/GeoTeachAI/quick.html)
- 新增 166 份 WDI 教學摘錄。依各 CSV 末欄保留世界銀行及上游署名和限制。選年、篩選經濟體及翻譯由 GeoTeachAI 整理。CC BY 4.0 及附加條款見表內。資料庫快照和世界銀行 API 同源，不能當作兩個獨立證據。
- 以 Python 3 執行 `python crosscheck.py` 可重新連線檢查 WDI 及巴西普查案例。原站改版、修訂或未連線時須查明差異。執行 `python build.py` 更新網頁，再以 `python verify.py` 測試。另傳入巴西原始 JSON 檔路徑可驗證連線案例。
- 下載版 1:10m 界線與製圖版 1:50m 用途不同。使用 Natural Earth 公眾領域資料。將 [目錄](api/regions.json) 的 adm1、adm0 原檔依序傳給 regions.py，需 pyshp 和 shapely 2。WMTS 僅收錄連線說明，權利歸各機構。大型影像不入庫。

### 依課綱找資料

從 [學習內容](https://hch-stack.github.io/GeoTeachAI/curriculum.html) 選學段與主題，輸入「人口」或「地Ad-IV-2」即可查看參考卡、原站、課綱頁碼及可用的試算表。國小中高年級社會、國中地理及普通高中地理合計 280 條。教材配對由本站整理，僅供教學參考。未配對的條目也可推薦資料。

#### 用一個課綱代碼備課

1. 打開 [地Ad-IV-2 臺灣的人口組成](https://hch-stack.github.io/GeoTeachAI/curriculum.html?keyword=地Ad-IV-2)，先讀「試著做」和「還要查什麼」。
2. 選 C49 下載試算表，或開啟資料卡畫臺中市高齡人口比例圖。比較兩區時，各自用高齡人數除以該區年底人口再乘 100。C49 已包含在 C08，切勿重複加總。
3. 按「複製給 AI」貼到自己的 AI。若它讀不到網址，下載表格給它。請要求它列出原始來源、年份、分母和不能推論的部分。

課綱初審由 AI 模擬三學段教師逐條試讀，未經真人教師實地驗收。200 條附部分試算資料、65 條需到原站取用、15 條提供課堂活動。試算表只支持對應欄位，活動可能還需要實察、照片或其他證據。原始來源與下載檔核對紀錄見 [116 份快照核對紀錄](api/evidence.json)，檔案指紋可檢查版本，不能證明資料本身正確。
