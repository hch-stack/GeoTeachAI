# GeoTeachAI 核心資料庫

[教師搜尋](https://hch-stack.github.io/GeoTeachAI/core.html) · [AI 統一入口](https://hch-stack.github.io/GeoTeachAI/read.html) · [短目錄](https://hch-stack.github.io/GeoTeachAI/core/guide.json)

## 先選教學問題

| 問題 | 適用資料 | 要提醒學生的事 |
|---|---|---|
| 橫越中央山脈到海盆，高程在哪一段變化最快？ | [地形剖面](https://hch-stack.github.io/GeoTeachAI/core.html?id=NAT016&plot=line) | 每 0.25° 取樣，兩點高差要除以水平距離。無法據此讀出精確山頂高度。 |
| 東京的月平均氣溫如何變化？ | [測站年內變化](https://hch-stack.github.io/GeoTeachAI/core.html?id=TN-JA000047662&plot=line) | 一站的多年逐月平均，不能拿來證明長期升溫。 |
| 鄉鎮人口改變有多少與遷移有關？ | [遷移](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWMI202512)與[出生死亡](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWVS202512) | 配對相同代碼、相同月份。全年請加總 12 個月。出生減死亡、遷入減遷出都可以是負數。 |
| 印度與肯亞都市化進程有何不同？ | [印度](https://hch-stack.github.io/GeoTeachAI/core.html?id=REGIND&plot=SP.URB.TOTL.IN.ZS)與[肯亞](https://hch-stack.github.io/GeoTeachAI/core.html?id=REGKEN&plot=SP.URB.TOTL.IN.ZS) | 先核對各國都市定義，再比較共同年份。 |
| 森林占陸地面積比率有哪些地區差異？ | [全球森林](https://hch-stack.github.io/GeoTeachAI/core.html?id=WB-AG.LND.FRST.ZS&plot=2020) | 跨年色階會改變。請比較原值或自行統一級距。 |

## 跨期與區域比較

- [東京測站](https://hch-stack.github.io/GeoTeachAI/core.html?id=TB-JA000047662&plot=line) 可切換到同站另一時期。1,621 站符合兩段時期的門檻。以相同站號、相同月份比較 1961–1990 與 1991–2020，每個月各需至少 27 個有效年份。兩期平均差不能單獨說明逐年趨勢或成因。[氣溫查核](../library/spatial/baseline/README.md)
- [東部與南部非洲](https://hch-stack.github.io/GeoTeachAI/core.html?id=ZONE-AFE&plot=SP.POP.TOTL) 等 10 表採用世銀彙總，涵蓋世界、七個區域和兩個非洲次區域，1990–2024 年共 10 項指標。區域可能重疊，切勿重複加總。先看[指標定義、權重與出處](../library/data/regions/sources.json)，原始 ZIP 較大。
- [臺灣鄉鎮全年出生登記](https://hch-stack.github.io/GeoTeachAI/core.html?id=TWA2025&plot=births) 等 8 表按 2018–2025 各登記年彙整十二個月，保留 368 區代碼。出入遷移和出生死亡分列來源。自然增減與淨遷移採雙向分層設色，橙色為負，米白為零，藍色為正。月表與年表固定在正負 100 人分級，宜比較相同期間。登記數差會受人口規模影響。另四項登記總數採分級符號圖。

## 氣候圖、人口結構與延伸來源

- [氣候圖](../library/spatial/weather/README.md) 取四洲 17 站 1991–2020 年逐日觀測。每月須有至少 27 個完整年。溫度是日最高、日最低的月平均，右軸是平均月降水量，兩軸獨立縮放。雨日採至少 1 mm 降水，含雪水當量。站點無法代表全洲。
- [鄉鎮年齡結構](../library/data/ages/README.md) 取 2018–2025 年底戶籍人口。高齡占比以未四捨五入的實際人數分級。扶養比為每百名 15–64 歲人口對應的幼年及高齡人口，依各年分位設色，跨年請比較數值。
- [延伸服務](../library/resources/README.md) 僅提供取用途徑、授權與查核層級，不列入可試算表或獨立來源計數。

## 資料與使用條件

- [統計資料](../library/data/README.md) 的世界表取用 World Bank WDI 年度序列和各原機構資料，選取 1990 至 2025 年間的基準年份。每指標至少兩個年份、每年最少 30 個非彙總經濟體有值。非連續年度。使用時須保留來源、上游署名、CC BY 4.0、單位與加工說明。原始欄名以英文為準。出生時平均餘命序列有異常跳動，新增表已排除 SP.DYN.LE00 系列，舊資料卡須另查原站。
- 217 個經濟體的比較表另由世界銀行 API 擷取 2010–2024 年 10 項指標。兩條取用路徑交集的 19,313 個數值相符，屬同源比對。不同指標需各用適合的分母，GDP 比率可能大於 100%，成長率可以為負數。
- [內政部戶政司](../library/data/taiwan/README.md) 2018–2025 年逐月出生、死亡及戶籍遷移，另有 10 份歷年人口密度表。原目錄保留 2015、2020、2025 年密度表。2025 年界線套用於過去年份只供教學比較。核對 368 鄉鎮共 2,944 筆年度人口變化，與全年逐月自然增減加上淨遷移相符。戶籍變動不完全等於實際居住人口變化。
- [空間資料](../library/spatial/README.md) 保存 158 條 NOAA ETOPO 2022 高程剖面與 2,740 站 GHCNm v4 QCF 氣溫衍生表。後者每一度格最多選一站，每月最少 27 個有效年，年期 1991–2020。北美與俄羅斯站較多，臺灣沒有符合本次門檻的站，請改查[臺灣氣象站](https://hch-stack.github.io/GeoTeachAI/directory.html?q=測站)。不把氣溫表當作官方常年值。地形資料的 CC0 不套用到氣象資料。
- 本站不保存大型遙測影像。公眾可免費讀取。原資料授權、重建方式及查核程式見各資料夾，網站不會自動以新版本覆蓋已審資料。

## 取用和備援

從 [read.html](https://hch-stack.github.io/GeoTeachAI/read.html) 找到 [core/guide.json](https://hch-stack.github.io/GeoTeachAI/core/guide.json)，選主題及地區後，開啟目標卡的 json 或 csv。charts 以年份、指標代碼或欄名對應瀏覽器網址。找不到設定就提供原卡 page，請勿自行拼出圖號。若已知卡號，可在 [search.json](https://hch-stack.github.io/GeoTeachAI/core/search.json) 找到第二欄的批次名稱，再開啟同目錄的批次 JSON。

下載檔與索引由同一次 GitHub Pages 部署發布。瀏覽器依 SHA-256 比對兩種格式，連線失敗或版本不符時才取主站同版壓縮備份。備份仍不符會停止。這是防止版本混用的機制，不能證明資料的地理意義或取代獨立觀測。AI 無法直接開啟原始檔時，請將 page 交給使用者。能取得檔案並不保證特定 AI 服務一定能連線。

統計單位為卡號和獨立 CSV 檔，並非獨立觀測機構。各測站、各經濟體、各期表分別列卡。不同主題可能引用同一原始觀測。統計地圖按資料、指標和年份的可重現設定計算，剖面與折線圖另計。課綱配對沿用原審查結果。

## 維護

在主倉庫的 `library/data/` 或 `library/spatial/` 更新資料並完成複核後，從倉庫根目錄執行以下命令。全倉追蹤檔案合計上限為 700 MB（700,000,000 位元組），包含網站、原檔、索引與備份，不計 Git 歷史。重建後確認舊批次若有移除需要相容措施，再一併提交目錄與備份。不要直接修改自動產物。

```sh
python3 core_build.py
python3 build.py
python3 check_core.py --render
python3 quality.py
python3 verify.py
```

## 靜態閱讀與比較

執行上列兩個建置步驟後，plain_tables.py 依卡片原檔產生 tables/ 的靜態頁及主題摘要，comparison_pack.py 產出 comparedata/ 的跨表資料。不可直接修改生成檔。既有來源指引沿用 data/ 中的 HTML。合併表、氣候摘要與比較頁均不重複累計為資料卡。

[亞洲增補](../library/spatial/weatherplus/README.md)採用相同觀測完整性規則。南美洲與非洲未通過的候選站保留逐月紀錄，不推論整洲無可用資料。[六份試算案例](../library/data/cases/README.md)只提供適合該尺度的計算表，不自動產生地圖。
