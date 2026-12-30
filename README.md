<img src="logo.svg" width="64" alt="GeoTeachAI">

# GeoTeachAI｜地理教學 AI

**給地理教師和 AI 共用的免費地理資料庫**　·　開發者 [HgeoH](https://github.com/hch-stack)　·　[English](README_EN.md)

[開啟 GeoTeachAI](https://hch-stack.github.io/GeoTeachAI/) · [依課綱找資料](https://hch-stack.github.io/GeoTeachAI/curriculum.html) · [搜尋資料卡](https://hch-stack.github.io/GeoTeachAI/directory.html) · [交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html) · [畫統計地圖](https://hch-stack.github.io/GeoTeachAI/stats.html)

備課時，我常想先弄清楚兩件事。這個數字從哪裡來？換一種畫法，學生會不會讀出不同的意思？

我把政府機關、國際組織和研究機構發布的地理資料，依臺灣十二年國教課綱與教學主題整理成資料卡。你可以自己查原始出處、下載試算表，也可以把網址交給常用的 AI。**不用訂閱 AI，也不用安裝軟體，就能在瀏覽器裡用 Python 畫圖。**

[安裝「地理資料」Skill](skills/README.md) · [複製簡版設定](https://hch-stack.github.io/GeoTeachAI/handoff.html#geo-skill)

## 用中文指定地圖與圖層

**新增官方原表驗證**　[按主題選資料](https://hch-stack.github.io/GeoTeachAI/official/index.html) · [給 AI 的精簡索引](https://hch-stack.github.io/GeoTeachAI/official/finder.json) · [自動查核操作說明](official/README.md)

**用中文提問**　[比較臺灣各鄉鎮高齡人口比例，疊加河川與臺鐵車站](https://hch-stack.github.io/GeoTeachAI/?探究=比較2018到2025年臺灣各鄉鎮高齡人口比例變化加上河川和臺鐵車站#map)

從首頁選「AI 查證與製圖」，填入地區、年份及指標。AI 可將公開問題編碼後放入 `?探究=問題#map`，或把完整問句作為 Python 工具的一個參數。支援一項指標兩年差額，或兩項指標同年比較。條件不符時先確認，不以相近資料代替。

[從首頁查資料與製圖](https://hch-stack.github.io/GeoTeachAI/official/start.html) · [自動查證與 Python 製圖](https://hch-stack.github.io/GeoTeachAI/official/flow.md) · [下載 Python 工具包](https://hch-stack.github.io/GeoTeachAI/official/flow.zip)

270 份官方下載原表可重建 395 份年度統計表，涵蓋臺灣鄉鎮農業、年底人口、縣市刑案與所得，以及全球人口、土地、農業、能源和排放指標。同一來源衍生的表格不重複計為獨立觀測。

在「快速找圖」輸入一句話，按「依這句話製圖」。例如[畫 2025 年臺灣縣市刑案發生率加河流](https://hch-stack.github.io/GeoTeachAI/studio.html?需求=畫2025年臺灣縣市刑案發生率加河流)。工坊會比對已收錄的指標、地區、年份和圖層。無法唯一配對時，請改從清單選擇。

想找其他指標，請把[官方資料轉 CSV 指引](https://hch-stack.github.io/GeoTeachAI/official/index.html)交給 AI。清單內 68 項指標、395 份年度表可直接製圖，或下載 CSV 自行疊圖。相同指標可跨年相減，不同指標可並列同年共同地區。查核範圍及限制列在每份資料旁。

[試畫臺中市各區高齡人口與臺鐵車站](https://hch-stack.github.io/GeoTeachAI/studio.html?製圖=2025年臺中市高齡人口比例&圖層=臺鐵車站) · [中文製圖目錄](https://hch-stack.github.io/GeoTeachAI/studio/zh.html) · [用自己的 Excel、CSV 疊圖](https://hch-stack.github.io/GeoTeachAI/?custom=1#map)

鄉鎮統計地圖可在「只看這個區域」選縣市或完整鄉鎮市區名稱，再選取當地有資料的圖層。複製製圖連結即可分享本站地圖。自備資料只在瀏覽器處理，請勿放入學生個資，分享時請下載圖檔。

## 第一次使用，先比較這兩張地圖

**2025 年底，臺中市哪一區的高齡人口最多？哪一區的居民中，高齡人口占比最高？**

1. 開啟[高齡人口數分級符號圖](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-age65-symbol-%E8%87%BA%E4%B8%AD%E5%B8%82)，找出符號最大的行政區。
2. 換看[高齡人口占比分層設色圖](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C49-2025-rate-shade-%E8%87%BA%E4%B8%AD%E5%B8%82)，請學生對照圖例，看看哪些區落在最高一級。
3. 打開 [29 區數值表](https://hch-stack.github.io/GeoTeachAI/answers/C49.txt)，確認同一級裡哪一區的數值最高。要放進簡報或學習單，可在製圖頁按「下載 SVG 地圖」。

### 選底圖、統計資料和參考圖層

[地理製圖工坊](https://hch-stack.github.io/GeoTeachAI/studio.html) · [純空白底圖](https://hch-stack.github.io/GeoTeachAI/blank.html) · [AI 製圖速查](https://hch-stack.github.io/GeoTeachAI/studio/index.html) · [專案規格](docs/studio.md)

想把不同來源的資料放在同一張圖，可以先輸入「2025 臺灣 刑案 加上臺鐵車站」，選圖後再按製圖。也能從 [疊圖速查](https://hch-stack.github.io/GeoTeachAI/studio/mix.html) 複製完整網址。站點及城鎮只供定位，不能用來解釋刑案發生原因。

- [臺北市蔬菜交易來源地與臺鐵車站](https://hch-stack.github.io/GeoTeachAI/studio.html?map=C45-1&layers=rail) 保留未分區的「其他」。
- [全球高程與海深](https://hch-stack.github.io/GeoTeachAI/studio.html?map=SURFACE22-1) · [臺灣周邊地形](https://hch-stack.github.io/GeoTeachAI/studio.html?map=SURFACETW-1) · [臺中局部土地覆蓋](https://hch-stack.github.io/GeoTeachAI/studio.html?map=COVER21-1)
- [2025 年縣市刑案發生率](https://hch-stack.github.io/GeoTeachAI/studio.html?map=TWCR2025-1) 按機關別統計。也能[查其他年份、扶養比與所得](https://hch-stack.github.io/GeoTeachAI/studio/twlocal-1.html)。
- [臺鐵車站定位](https://hch-stack.github.io/GeoTeachAI/studio.html?map=T3903-1) 和 [臺灣海峽至琉球海溝剖面取樣路線](https://hch-stack.github.io/GeoTeachAI/studio.html?map=ZE01-1)。
- [亞洲各國長期平均年降水量，搭配河川與緯線](https://hch-stack.github.io/GeoTeachAI/studio.html?map=G-WB5104-2022-value-shade-asia&layers=rivers,latitude)。2022 是資料欄年份，這張圖呈現長期平均。
- [臺灣鄉鎮水稻種植面積與河川](https://hch-stack.github.io/GeoTeachAI/studio.html?map=FARMRICET-2025-area-symbol-town&layers=rivers)。圓心代表行政區，不能當作稻田位置。

把首頁網址貼給自己的 AI，說明想畫的地區、指標和年份。請 AI 依製圖目錄提供相符網址，開啟後即可預覽、調整及下載。不需登入或付費。

**要印給學生？** 製圖完成後，按「列印預覽」，再按「列印或另存 PDF」。預覽會依圖形比例安排 A4 直向或橫向。若要放進講義並保留放大時的清晰度，按「下載黑白版 SVG」。[試看臺中市高齡人口比例黑白版](https://hch-stack.github.io/GeoTeachAI/C49-bw.svg)

彩色與黑白版使用同一份資料、界線和分級。請依圖例判讀深淺、線型及紋理。使用 `draw.py` 或 `geoteach.py` 指定圖號時，會同時寫出原圖與檔名結尾為 `-黑白.svg` 的圖檔。

[看 30 秒操作影片](https://hch-stack.github.io/GeoTeachAI/docs/media/taichung.mp4) · [下載臺中市試算表](https://hch-stack.github.io/GeoTeachAI/samples/C49.csv) · [查看資料卡與來源](https://hch-stack.github.io/GeoTeachAI/data/C49.html)

<details>
<summary>展開看答案、計算方式與課堂討論</summary>

| 行政區 | 65 歲以上戶籍人口 | 年底戶籍總人口 | 高齡人口占比 |
|---|---:|---:|---:|
| 北屯區 | **50,133 人** | 317,182 人 | 15.81% |
| 東勢區 | 11,821 人 | 46,488 人 | **25.43%** |

北屯區的高齡人口最多，東勢區的占比最高。以東勢區為例，11,821 ÷ 46,488 × 100 ≈ 25.43%。

**可以接著問學生**　如果要安排長者健檢名額，你會先看哪張圖？如果要比較各區的人口年齡結構呢？戶籍人口與實際居住人口可能不同，規劃服務時還需要哪些資料？

資料來自[內政部戶政司](https://data.gov.tw/dataset/77132)。[C49](https://hch-stack.github.io/GeoTeachAI/data/C49.html) 擷取自 [C08](https://hch-stack.github.io/GeoTeachAI/data/C08.html) 的臺中市資料。兩張卡共用同一來源，不能當作兩份獨立證據。

</details>

## 想請自己的 AI 幫忙？

把下面這段貼到 Muse、ChatGPT 或 Claude。換掉地區、年份和問題，就能用在其他單元。

```text
請使用 https://hch-stack.github.io/GeoTeachAI/
我要帶高中生比較 2025 年底臺中市各區的人口老化情形。
請找出 65 歲以上戶籍人口最多、占比最高的行政區，列出原始數值、分母、算法與出處。
請用 Python 畫出人數的分級符號圖和占比的分層設色圖。
如果你無法執行 Python，請提供本站對應的兩個完整製圖網址。
請說明你實際查閱了哪些資料。無法核實的數字或連結，請不要猜。
```

各平台免費版能讀取的網頁與執行的工具不同。遇到以下情況，可以這樣做。

| 遇到的情況 | 下一步 |
|---|---|
| AI 看得到首頁，卻找不到數字 | 把[問題索引](https://hch-stack.github.io/GeoTeachAI/answers/index.txt)的網址貼給它，或直接貼上需要的短表。 |
| AI 完全打不開網頁 | 到[交給我的 AI](https://hch-stack.github.io/GeoTeachAI/handoff.html)選取資料，複製數值和來源，再貼回對話。 |
| AI 能分析，卻不能畫圖 | 開啟它提供的本站製圖連結，或自己選[統計地圖](https://hch-stack.github.io/GeoTeachAI/stats.html)。第一次使用需連網載入 Python。 |

## 從正在教的單元找資料

| 想帶學生探討的問題 | 可以從這裡開始 |
|---|---|
| 同一個地方，人口減少是因為出生少，還是遷出多？ | [鄉鎮市區歷年人口與遷移](https://hch-stack.github.io/GeoTeachAI/comparedata/index.html) |
| 東京一月均溫在兩個時期相差多少？ | [同一測站的兩期比較](https://hch-stack.github.io/GeoTeachAI/core.html?id=TB-JA000047662&plot=compare) |
| 山脈剖面上的最高樣點就是山頂嗎？ | [臺灣中央山脈高程剖面](https://hch-stack.github.io/GeoTeachAI/core.html?id=NAT016&plot=line) |
| 稻米種植面積最大的縣市，收穫量也最高嗎？ | [臺灣農業資料](https://hch-stack.github.io/GeoTeachAI/agriculture.html) |
| 為什麼巴西同一年會有兩個人口數？ | [人口普查與世界銀行年中估計](https://hch-stack.github.io/GeoTeachAI/comparedata/brazil.html) |

<details>
<summary>查看課綱查詢畫面</summary>

![依學段、主題與學習內容找資料](docs/media/curriculum.png)

</details>

<details>
<summary>看四種統計地圖範例，點圖片可開啟製圖頁</summary>

| 分層設色圖 · 比較比例 | 分級符號圖 · 比較總量 |
|---|---|
| [![臺灣縣市高齡人口比例](docs/media/age.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-rate-shade-county) | [![臺灣鄉鎮市區總人口](docs/media/population.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-total-symbol-town) |
| 留意圖例，切換地區後分級可能改變。 | 圓的大小代表數量級別，圓心為行政區代表點。 |
| **點子圖 · 看數量分布** | **等值線圖 · 看高程變化** |
| [![各縣市稻米種植面積](docs/media/rice.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=FARMRICEC-2025-area-dot-county) | [![喜馬拉雅山區高程](docs/media/elevation.png)](https://hch-stack.github.io/GeoTeachAI/stats.html?map=ETOPO-2022-height-contour-himalaya) |
| 點位在區內隨機配置，不能據此定位稻田。 | NOAA 高程格網每 0.25° 取樣，適合判讀區域地形。 |

[自備 Excel 或 CSV](https://hch-stack.github.io/GeoTeachAI/?custom=1#map) 可畫百分比分層設色圖。國家填三碼代碼，如 JPN、KOR。臺灣填完整地名，如臺中市東勢區。系統依資料自動選擇全球、大洲、縣市或鄉鎮市區。20% 請填 20。檔案在瀏覽器內處理，請勿提供學生個資。

[更多圖表](https://hch-stack.github.io/GeoTeachAI/charts.html)　·　[臺灣農業](https://hch-stack.github.io/GeoTeachAI/agriculture.html)　·　[跨年比較](https://hch-stack.github.io/GeoTeachAI/compare.html)　·　[多圖層空間分析](https://hch-stack.github.io/GeoTeachAI/spatial/explore.html)

</details>

## 資料如何整理與查證？

<!-- counts -->
| 原目錄主題 | 全站資料卡 | CSV 統計表 | 課綱學習內容 | 其中附試算表 | 統計地圖設定 |
|---:|---:|---:|---:|---:|---:|
| 11 | 7,717 | 6,571 | 280 | 200 | 8,312 |
<!-- /counts -->

同一機關可以提供多張卡，同一張卡也能畫出多種地圖。**標示「來源指引」的卡片，仍需前往原站查詢數值。** 課綱附有試算表，表示有資料可供練習，涵蓋範圍請看各卡說明。

| 層次 | 收錄內容 | 用途 |
|---|---|---|
| A．可信任資料來源 | 政府機關、國際組織、研究機構與開放資料平臺 | 查發布單位、原始出處與授權 |
| B．地理資料與空間服務 | [行政區界線、歷史地圖、衛星影像與圖磚服務](https://hch-stack.github.io/GeoTeachAI/atlas.html) | 確認範圍、年代與解析度。大型圖資保留原始服務入口 |
| C．常用核心資料庫 | [整理過的統計表與空間資料](https://hch-stack.github.io/GeoTeachAI/core.html) | 下載、計算、比較與製圖 |

上課前，請先核對**年份、空間範圍、統計定義、單位與分母**。缺值不能當成零，兩種現象出現在同一地點，也不足以證明因果。引用時請註明原始提供者、資料期間及處理方式，並遵守各資料的授權條款。

## AI-Ready｜給 AI 與開發者

網站把原值、欄位、來源、使用限制與可用的 Python 製圖網址整理成純文字，讓無法操作網頁選單的 AI 也能取用。每頁最多 30,000 位元組。遇到分頁，請讀完全部資料再做整體排名。

| 需要的資料 | 入口 |
|---|---|
| 從教師問題找資料 | [純文字問題索引](https://hch-stack.github.io/GeoTeachAI/answers/index.txt) · [分層閱讀頁](https://hch-stack.github.io/GeoTeachAI/read.html) |
| 依卡號取得網址、筆數與頁數 | [全庫 JSON 目錄](https://hch-stack.github.io/GeoTeachAI/answers/cards.json) · [完整數值表](https://hch-stack.github.io/GeoTeachAI/tables/index.html) |
| 查統計地圖與支援的設定 | [統計地圖目錄](https://hch-stack.github.io/GeoTeachAI/api/stat-maps.json) · [核心資料目錄](https://hch-stack.github.io/GeoTeachAI/core/guide.json) |
| 查資料處理與驗收方式 | [免費 AI 取用指引](docs/free-access.md) · [技術文件](docs/access.md) · [核心資料與品質說明](docs/core.md) |

## 一起維護 GeoTeachAI

發現數字有誤、連結失效，或想推薦教學資料，歡迎[填寫回報表單](https://forms.gle/mjpzQpvxg2ZSvfqYA)。不用寫程式，也不用有 GitHub 帳號。請附上資料卡編號或網址、問題所在和可供核對的來源，並移除學生個資。

網站與資料由同一個 GitHub 倉庫維護，容量預算為 700 MB。想參與編輯，請先閱讀[共同維護流程](CONTRIBUTING.md)與[資料審查規範](AI-READY.md)，也可以在 [GitHub Issues](https://github.com/hch-stack/GeoTeachAI/issues) 提出建議。

[![資料送審](https://github.com/hch-stack/GeoTeachAI/actions/workflows/quality.yml/badge.svg)](https://github.com/hch-stack/GeoTeachAI/actions/workflows/quality.yml)
