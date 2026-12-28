# GeoTeachAI 自然地理

[統一入口](https://hch-stack.github.io/GeoTeachAI/read.html) · [地形剖面使用說明與查核](nature/README.md) · [逐站氣溫目錄](climate/index.json)

## 如何選測站

採用 NOAA NCEI [GHCNm v4 月均溫](https://www.ncei.noaa.gov/pub/data/ghcn/v4/) QCF 品質控制與均一化資料。引用 Menne et al. (2018), [The Global Historical Climatology Network Monthly Temperature Dataset, Version 4](https://doi.org/10.1175/JCLI-D-18-0094.1)。此處只發布 GeoTeachAI 衍生的 12 個月平均與有效年數，未再散布原始逐年觀測。請保留上游署名與處理方式，不表示 NOAA 認證。氣溫資料不適用地形圖層的 CC0 標記。

每個經緯一度格選一站。1991–2020 年各月分別排除缺測與品質標記，每月至少 27 個有效年份，依最少有效年、合計有效月數、站號依序擇優。採十進位半偶取整到小數第二位。格內不插補，無合格測站便留白。這是單站氣溫的教學摘要，不能代表整格、整國或全球平均。臺灣在這組篩選下沒有入選站。名稱可能重複，請依站號及經緯度確認。[站號前綴](climate/fips.json)使用 [NOAA 國別對照](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-countries.txt)，並非 ISO 代碼。

核對 [版本與原檔摘要](climate/provenance.json)後，在 `library/spatial/` 下執行 `python climate/derive.py ghcnm.tavg.latest.qcf.tar.gz`。用 `python climate/audit.py 解壓目的目錄` 獨立檢查解壓後子目錄的 dat 與 inv。最新檔可能改版，更新前須重新審查授權、覆蓋率和站點差異。
