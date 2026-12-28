# 世界區域地理 · 經濟體剖析卡

每個經濟體一張表，每年一列，提供 2010–2024 年的十項 WDI 指標。從 [index.json](index.json) 按名稱或代碼尋找跨年資料，CSV 和 JSON 的檔案路徑從倉庫根目錄起算。中文名沿用 GeoTeachAI 的代碼對照。地區指世界銀行經濟體分組，與洲別、次國家行政區或主權地位無關。

[日本範例 CSV](REGJPN.csv) · [日本範例 JSON](REGJPN.json) · [指標定義、原供稿方、版本與原始回應摘要](sources.json)

- JSON 的 fields、labels 和 rows 按位置對應。先選年份與欄位，保留原單位。空白或 null 不等於零。每欄各自計算可比較年份，不能把缺年當成平滑成長。
- 選擇中亞與大洋洲經濟體比較人口密度時，分母是陸地面積。比較香港、日本、印尼時也須留意統計尺度，不可用經濟體平均值推論某座城市。
- 都市人口按各地統計定義。森林與農地按陸地面積計，比率變動請用百分點。當年美元的人均 GDP 未調整物價與匯率，並非實質成長率。
- 原始檔採世界銀行 World Development Indicators，逐指標核對 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 與[世界銀行附加條款](https://data.worldbank.org/summary-terms-of-use)。GeoTeachAI 摘取指定期間、排除彙總、依經濟體與年份配對、增加中文欄名。引用及再散布請保留原始提供者、指標、版本、來源與修改紀錄，並附上 sources.json。不得暗示原機構背書或將授權推及上游完整資料庫。
- 查證時區分資料通路及獨立來源。世界銀行 API 的分國查詢、全經濟體查詢、WDI 跨國主題表及主站 RG 卡可能是同一筆資料。不能重複加總或當成四個獨立證據。

## 維護與複核

使用 Python 3.10 以上，無須安裝其他套件。請在獨立工作副本更新，每次更新必須保留原版並檢查差異。

- `python profiles/build_profiles.py --check` 離線核對全部 CSV 與 JSON、年份、欄序、單位與合理值域。
- `python profiles/verify_api.py` 抽查 14 個經濟體的國別 API。可另列三碼，例如 `python profiles/verify_api.py PER KAZ`。
- `python profiles/audit_world.py WDI_CSV.zip` 用 [WDI 整包檔案](https://databank.worldbank.org/data/download/WDI_CSV.zip) 核對 world 表與重疊年份。應使用與 world/provenance.json 摘要相同的版本。若版本變更，先查核差異，不能用新值追溯覆寫舊值。
- `python profiles/build_profiles.py` 重新下載各指標與授權欄位後生成新快照。如需保留下載檔，使用 `--cache` 指向倉庫外的新空目錄。原始 API 可能更新，歷史精確值以原始提交快照為準。
