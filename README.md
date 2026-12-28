<img src="logo.svg" width="68" alt="GeoTeachAI">

# GeoTeachAI 地理教學 AI

**從一個地理問題出發，找到可追溯的資料，畫出能核對的地圖。**

由 **HgeoH** 開發。教師可以依課綱找資料，也能把網址交給自己的 AI。瀏覽器可免費執行 Python，無須安裝軟體或訂閱 AI。

[核心資料庫](https://hch-stack.github.io/GeoTeachAI/core.html)　·　[開啟網站](https://hch-stack.github.io/GeoTeachAI/)　·　[依課綱找](https://hch-stack.github.io/GeoTeachAI/curriculum.html)　·　[搜尋資料](https://hch-stack.github.io/GeoTeachAI/directory.html)　·　[統計地圖](https://hch-stack.github.io/GeoTeachAI/stats.html)　·　[交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)　·　[English](README_EN.md)

[![資料送審](https://github.com/hch-stack/GeoTeachAI/actions/workflows/quality.yml/badge.svg)](https://github.com/hch-stack/GeoTeachAI/actions/workflows/quality.yml)

## 30 秒試一題

**2025 年底，臺中市哪一區的高齡人口最多？換成「比例最高」，答案會一樣嗎？**

[看 30 秒操作影片](https://hch-stack.github.io/GeoTeachAI/docs/media/taichung.mp4)　·　[直接看人數圖](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-age65-symbol-%E8%87%BA%E4%B8%AD%E5%B8%82)　·　[直接看比例圖](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C49-2025-rate-shade-%E8%87%BA%E4%B8%AD%E5%B8%82)

**自己找資料**　打開[課綱查詢](https://hch-stack.github.io/GeoTeachAI/curriculum.html)，選「國中地理」，輸入「地Ad-IV-2」。開啟 [C49 資料卡](https://hch-stack.github.io/GeoTeachAI/data/C49.html)，核對年份與欄位，按「開啟統計地圖」。畫好後可下載 SVG，放大投影或印在學習單上。

**請 AI 找資料**　複製整段到 Muse、ChatGPT 或 Claude，也可以換成自己的問題。

```text
請使用 https://hch-stack.github.io/GeoTeachAI/read.html
比較 2025 年底臺中市各區 65 歲以上戶籍人口的人數和比例。
哪一區人數最多？哪一區比例最高？請列出原始來源、分母和算法。
請用 Python 製圖。若無法執行，請從統計地圖目錄提供兩張圖的完整網址。
讀不到資料時，請說明缺少什麼，不要猜數字或網址。
```

如果 AI 讀不到網址，開啟[交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)，選好資料與地圖，再複製提問。也可以直接下載 [C49 試算表](https://hch-stack.github.io/GeoTeachAI/samples/C49.csv)。

<details>
<summary>展開核對答案與教學提示</summary>

北屯區有 50,133 位高齡人口，人數最多。東勢區的高齡人口占比最高，計算方式為 11,821 ÷ 46,488 × 100 ≈ 25.43%。

可以請學生討論，規劃服務名額和比較人口結構，應該各看哪張圖？這裡計算的是年底戶籍人口，實際居住人數與照護需求還需其他證據。

資料來自[內政部戶政司](https://data.gov.tw/dataset/77132)，也可查閱[本站欄位與來源紀錄](https://hch-stack.github.io/GeoTeachAI/data/C49.html)。C49 從 C08 摘出臺中市 29 區，兩者共用同一來源，不能互當獨立查證。

</details>

## 哪一張圖適合這堂課？

點圖即可用瀏覽器製圖。第一次需要連網載入 Python。

| 分層設色圖 · 比較比例 | 分級符號圖 · 比較總量 |
|---|---|
| [![臺灣縣市高齡人口比例](docs/media/age.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-rate-shade-county) | [![臺灣鄉鎮市區總人口](docs/media/population.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-total-symbol-town) |
| 留意圖例，切換地區後分級可能改變。 | 圓的大小代表數量級別，圓心為行政區代表點。 |
| **點子圖 · 看數量分布** | **等值線圖 · 看高程變化** |
| [![各縣市稻米種植面積](docs/media/rice.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=FARMRICEC-2025-area-dot-county) | [![喜馬拉雅山區高程](docs/media/elevation.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=ETOPO-2022-height-contour-himalaya) |
| 點位在區內隨機配置，不能據此定位稻田。 | NOAA 高程格網每 0.25° 取樣，適合判讀區域地形。 |

[自備 Excel 或 CSV](https://hch-stack.github.io/GeoTeachAI/?custom=1#map) 可畫百分比分層設色圖。國家填三碼代碼，如 JPN、KOR；臺灣填完整地名，如臺中市東勢區。系統依資料自動選擇全球、大洲、縣市或鄉鎮市區。20% 請填 20。檔案在瀏覽器內處理，請勿提供學生個資。

[更多圖表](https://hch-stack.github.io/GeoTeachAI/charts.html)　·　[臺灣農業](https://hch-stack.github.io/GeoTeachAI/agriculture.html)　·　[跨年比較](https://hch-stack.github.io/GeoTeachAI/compare.html)　·　[多圖層空間分析](https://hch-stack.github.io/GeoTeachAI/spatial/explore.html)

## 資料庫收錄了什麼？

<!-- counts -->
| 原目錄主題 | 全站資料卡 | CSV 統計表 | 課綱學習內容 | 其中附試算表 | 統計地圖設定 |
|---:|---:|---:|---:|---:|---:|
| 11 | 7,717 | 6,571 | 280 | 200 | 8,305 |
<!-- /counts -->

[比較東京兩期氣溫](https://hch-stack.github.io/GeoTeachAI/core.html?id=TB-JA000047662&plot=compare) · [東部與南部非洲人口](https://hch-stack.github.io/GeoTeachAI/core.html?id=ZONE-AFE&plot=SP.POP.TOTL) · [臺灣鄉鎮全年出生登記](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWA2025&plot=births)

[達爾文氣候圖](https://hch-stack.github.io/GeoTeachAI/core.html?id=WX-ASN00014015&plot=climate) · [鄉鎮高齡占比](https://hch-stack.github.io/GeoTeachAI/core.html?id=AGE2025&plot=senior_pct) · [淨遷移地圖](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWA2025&plot=net_moves) · [延伸資料來源](https://hch-stack.github.io/GeoTeachAI/resources.html)

[全部靜態數值表與來源](tables/index.html) · [鄉鎮八年合併表](comparedata/index.html) · [跨區人口比較](comparedata/population.html) · [巴西普查與年中估計](comparedata/brazil.html) · [河川、地質、農業及文化試算](tables/cases.html)

網站、統計資料與空間資料在同一倉庫維護，追蹤檔案合計上限為 700 MB。可直接試看[臺灣中央山脈剖面](https://hch-stack.github.io/GeoTeachAI/core.html?id=NAT016&plot=line)、[印度人口](https://hch-stack.github.io/GeoTeachAI/core.html?id=REGIND&plot=SP.POP.TOTL)、[臺灣鄉鎮出生登記](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWVS202512&plot=births)及[森林面積占比](https://hch-stack.github.io/GeoTeachAI/core.html?id=WB-AG.LND.FRST.ZS&plot=2020)。[核心資料與品質說明](docs/core.md) · [AI 核心目錄](https://hch-stack.github.io/GeoTeachAI/core/guide.json)。

同一來源可以有多張卡。一張卡也能依地區和圖種產生多個製圖連結。只有來源線索的卡片需要到原站取值，附試算表的課綱也可能只涵蓋部分問題。

| 層次 | 教師可以查什麼 |
|---|---|
| A · 來源目錄 | 誰發布資料？從資料卡追到政府機關、國際組織或研究單位。 |
| B · 資料與空間服務 | 哪一份表或地圖可用？查[行政界線、歷史地圖與圖磚](https://hch-stack.github.io/GeoTeachAI/atlas.html)。大型圖資保留服務入口。 |
| C · 常用核心資料 | 哪些能直接計算？下載已整理的統計快照，核對欄位、期間、單位與授權。 |

<details>
<summary>查看課綱查詢畫面</summary>

![依學段、主題與學習內容找資料](docs/media/curriculum.png)

</details>

## AI-Ready 與資料查證

把 [AI 閱讀入口](https://hch-stack.github.io/GeoTeachAI/read.html) 交給能讀網頁的 AI。程式可從[短目錄](https://hch-stack.github.io/GeoTeachAI/read/index.json)進入，按問題選[完整統計表](https://hch-stack.github.io/GeoTeachAI/api/tables.json)或[製圖資料包](https://hch-stack.github.io/GeoTeachAI/api/ready.json)。

要產生瀏覽器連結，請從[統計地圖目錄](https://hch-stack.github.io/GeoTeachAI/api/stat-maps.json)依卡號開啟 `links`，核對年份、範圍、單位與圖種，原樣提供 `url`。詳見[技術取用與查證](docs/access.md)。

**使用前請確認**資料年份、統計口徑、分母和界線版本。缺值不能當零，空間重疊不能單獨證明因果。引用時註明原始機關、期間、處理方式與授權。各資料依原提供者條款使用。

## 一起維護

不會寫程式也可以[回報錯誤](https://forms.gle/mjpzQpvxg2ZSvfqYA)或[推薦資料來源](https://hch-stack.github.io/GeoTeachAI/participate.html?type=suggest)。附上資料卡編號、原始網址與教學情境，就能幫助我們複核。請移除學生姓名、住址及其他可識別資訊。

[共同維護流程](CONTRIBUTING.md)　·　[資料審查規範](AI-READY.md)　·　[GitHub Issues](https://github.com/hch-stack/GeoTeachAI/issues)
