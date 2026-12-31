<img src="logo.svg" width="52" alt="GeoTeachAI">

# GeoTeachAI｜地理教學 AI

我把備課時常用的地理資料，依教學主題和臺灣十二年國教課綱整理在一起。你可以查原始來源、下載試算表，或直接用瀏覽器畫地圖。全站免費，不必註冊，也不必訂閱 AI。

**[開啟 GeoTeachAI](https://hch-stack.github.io/GeoTeachAI/)**　·　開發者 [HgeoH](https://github.com/hch-stack)　·　[English](README_EN.md)

[下載地理圖層](https://hch-stack.github.io/GeoTeachAI/gis/index.html) · [測站與鄉鎮 CSV](https://hch-stack.github.io/GeoTeachAI/gis/stations.csv) · [查統計排名](https://hch-stack.github.io/GeoTeachAI/rank/index.html)

GIS 或 Python 請優先用[精簡圖層清單](https://hch-stack.github.io/GeoTeachAI/gis/start.txt)的 GeoJSON。WGS84 依經度、緯度排列，**不翻轉 Y**。比較高低時先核對地區、年份、單位及缺值。[排名索引](https://hch-stack.github.io/GeoTeachAI/rank/index.json)只涵蓋收錄的觀測值。

[查教學用語、課綱與查證範圍](https://hch-stack.github.io/GeoTeachAI/guide/topics.html) · [參加教師試用](docs/teacher-trial.md) · [授權與署名](NOTICE.md)（程式 MIT，自寫教學文字及詞彙 CC BY 4.0，署名 HgeoH。第三方內容依原條款，Logo 保留權利。）

## 今天想做什麼？

| 我想… | 從這裡開始 |
| --- | --- |
| 找一份資料 | [搜尋地名、主題或資料卡編號](https://hch-stack.github.io/GeoTeachAI/directory.html)，先看年份、單位和涵蓋範圍 |
| 準備下一個單元 | [依課綱找資料](https://hch-stack.github.io/GeoTeachAI/curriculum.html)，選學段和主題，再展開學習內容 |
| 直接畫圖 | [統計地圖](https://hch-stack.github.io/GeoTeachAI/studio.html)，選擇資料與圖層 |
| 自己選底圖和圖層 | 打開[地理製圖工坊](https://hch-stack.github.io/GeoTeachAI/studio.html)，或[使用自己的 Excel、CSV](https://hch-stack.github.io/GeoTeachAI/?custom=1#map) |
| 請 AI 協助 | 到[交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)整理問題，複製到自己的 AI 對話 |

搜尋「少子化」可以找到出生登記與生育率資料。請先看卡片標示。**有數值**代表可下載，**已對照原表**只適用於列出的版本與欄位，**僅來源**須到原站查詢。測站張數含不同時期，同一測站可能有兩張卡。

## 第一次用，試著比較臺灣各地的人口老化

開啟下方範例，比較 2018 到 2025 年臺灣各鄉鎮高齡人口比例的變化，加上河川和臺鐵車站。

[直接開啟這張地圖](https://hch-stack.github.io/GeoTeachAI/?探究=比較2018到2025年臺灣各鄉鎮高齡人口比例變化加上河川和臺鐵車站#map)

先看圖例。這裡比較的是兩個年底戶籍人口中，65 歲以上人口占比相差多少**個百分點**。如果某地從 20% 升到 25%，就增加了 5 個百分點。想知道有哪些地方高齡人口最多，則要改看人數。河川和車站可以協助定位，光靠這張圖無法判斷人口老化的原因。

瀏覽器會執行 Python，第一次載入需要一點時間。完成後可核對數值，下載彩色版或黑白印刷版。也可以[從現成圖表挑選](https://hch-stack.github.io/GeoTeachAI/charts.html#catalog)，或下載[空白底圖](https://hch-stack.github.io/GeoTeachAI/blank.html)。

在「製圖」頁可切換統計地圖、空白底圖及自備資料。想自行挑選指標與疊加圖層，請選「統計地圖」。如需核對年份及原表，可開啟[官方指標入口](https://hch-stack.github.io/GeoTeachAI/official/start.html)。

<details>
<summary>更多範例與工具</summary>

- **臺灣人口**　[操作影片](docs/media/taichung.mp4) · [臺中市原值](samples/C49.csv) · [黑白印刷版](C49-bw.svg) · [臺灣各縣市資料卡](https://hch-stack.github.io/GeoTeachAI/data/C08.html)
- **區域比較**　[臺灣農業](https://hch-stack.github.io/GeoTeachAI/agriculture.html) · [世界指標跨年比較](https://hch-stack.github.io/GeoTeachAI/compare.html) · [各國資料](https://hch-stack.github.io/GeoTeachAI/comparedata/index.html)
- **選擇畫法**　[統計地圖](https://hch-stack.github.io/GeoTeachAI/stats.html) · [自選範圍做空間分析](https://hch-stack.github.io/GeoTeachAI/spatial/explore.html) · [製圖工坊說明](docs/studio.md)

</details>

## 怎麼讓自己的 AI 使用資料？

**已選好資料**　打開有試算表的資料卡，例如[臺中市各區高齡人口比例](https://hch-stack.github.io/GeoTeachAI/data/C49.html)，按「用這份資料提問與製圖」，確認問題與教學對象後複製給 AI。若卡片只列來源，請先到原站查詢。

**想讓 AI 自己找**　把下面兩行一起貼給能讀取網頁的 AI，換成你的教學問題。

> https://hch-stack.github.io/GeoTeachAI/
>
> 我想和高中生比較 2023 年各國的上網率與人均 GDP（當期美元）。請列出資料來源、年份與單位，只比較兩項都有資料的地區。請用 Python 製圖，或提供本站能直接開啟的製圖連結。無法查證的部分請明說。

各平台讀取網頁和執行 Python 的能力不同。AI 打不開網址時，改用資料卡複製數值，或直接在本站製圖。若年份、地區或指標不符，請勿以相近的資料代替。

## 資料從哪裡來？

- [原始來源](https://hch-stack.github.io/GeoTeachAI/external.html)收錄政府機關、國際組織和研究機構。原始圖資與資料表各有授權條件，引用時請保留出處。
- [地理資料卡](https://hch-stack.github.io/GeoTeachAI/directory.html)整理教學用途、相關課綱和來源。[地圖服務](https://hch-stack.github.io/GeoTeachAI/atlas.html)另列行政區界線、衛星影像與歷史地圖。
- [核心資料庫](https://hch-stack.github.io/GeoTeachAI/core.html)提供整理好的常用數值。[官方統計表](https://hch-stack.github.io/GeoTeachAI/official/index.html)可依指標與年份查找。下載同一機關的原表重算，可以核對轉檔與計算，仍需獨立來源才能進一步交叉查證。

<details>
<summary>AI-Ready 入口與開發文件</summary>

<!-- counts -->
| 原目錄主題 | 全站資料卡 | CSV 統計表 | 課綱學習內容 | 其中附試算表 | 統計地圖設定 |
|---:|---:|---:|---:|---:|---:|
| 11 | 7,717 | 6,571 | 280 | 200 | 8,312 |
<!-- /counts -->

對外分享請用[首頁](https://hch-stack.github.io/GeoTeachAI/)。靜態 HTML 保留連結與資料，瀏覽器另外整理教師看到的版面，不需要執行 JavaScript 才能取得索引。

| 用途 | 入口 |
| --- | --- |
| 依問題找資料 | [讀取指引](START.md) · [文字索引](answers/index.txt) · [分層閱讀頁](https://hch-stack.github.io/GeoTeachAI/read.html) |
| 查資料卡與數值 | [資料卡 JSON](answers/cards.json) · [數值表](https://hch-stack.github.io/GeoTeachAI/tables/index.html) · [核心資料目錄](core/guide.json) |
| 查證與製圖 | [指標索引](official/finder.json) · [官方資料處理](official/README.md) · [Python 工具](official/flow.md) · [統計地圖目錄](api/stat-maps.json) |
| 製圖連結 | [中文需求](https://hch-stack.github.io/GeoTeachAI/studio/zh.html) · [依資料卡找圖](https://hch-stack.github.io/GeoTeachAI/studio/index.html) · [疊圖組合](https://hch-stack.github.io/GeoTeachAI/studio/mix.html) · [Python 下載](https://hch-stack.github.io/GeoTeachAI/official/flow.zip) |
| 延伸使用 | [安裝地理資料 Skill](skills/README.md) · [免費 AI 取用指引](docs/free-access.md) · [技術文件](docs/access.md) · [品質說明](docs/core.md) |

本站使用 GitHub Pages，維持單一倉庫與 700 MB 容量預算。修改資料或版面後，請依[自動檢查流程](.github/workflows/quality.yml)重新產生並核對檔案，保留原有網址。

</details>

## 一起維護

看到錯字、失效連結或值得收錄的資料，歡迎[填寫回報表單](https://forms.gle/mjpzQpvxg2ZSvfqYA)。請附上網址或資料卡編號、問題和可供核對的來源，勿附學生個資。

[共同維護流程](CONTRIBUTING.md) · [資料審查規範](AI-READY.md) · [GitHub Issues](https://github.com/hch-stack/GeoTeachAI/issues)
