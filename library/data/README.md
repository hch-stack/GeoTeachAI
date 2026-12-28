# GeoTeachAI 地理統計資料

[教師入口](https://hch-stack.github.io/GeoTeachAI/core.html) · [AI 統一入口](https://hch-stack.github.io/GeoTeachAI/read.html)

- [世界區域指標](world/index.json) 依指標取跨國多年度表。[代碼](world/economies.json)對應 World Bank 經濟體，不含區域加總。年份為抽樣，空白及 null 均為缺值。
- [各經濟體剖析](profiles/README.md) 依經濟體取多項指標。與世界表重疊值來自同一機構，不能視為獨立證據。
- [臺灣鄉鎮](taiwan/README.md) 按戶籍登記月份取人口動態及遷移，密度依年底人口與面積表。

世界表取自 [World Bank WDI](https://databank.worldbank.org/data/download/WDI_CSV.zip)，僅收錄 WDISeries 明示 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 且有來源的年度指標。資料由 GeoTeachAI 選年、去除彙總區和資料稀少年份並轉檔。原始提供者見各 JSON 的 credit。請一併保留原始提供者、世界銀行、指標代碼、年份、版本和加工說明，遵守[資料使用條款](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets)。本專案未獲原機構背書。跨年比較須核對原始腳註、估計方法及價格基準，跨國不得直接比較本國貨幣金額。

重建請核對 [provenance](world/provenance.json) 的版本和摘要後，在工作分支的 `library/data/` 下執行 `python world/extract.py WDI_CSV.zip` 和 `python profiles/audit_world.py WDI_CSV.zip`。本站不從最新版自動覆寫歷史版本。臺灣資料授權與檢查流程見各子目錄。
