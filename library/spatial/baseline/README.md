# 同站逐月平均氣溫比較

[1961–1990 測站目錄](index.json) · [1991–2020 測站目錄](../climate/index.json) · [資料版本](provenance.json)

例如[東京站前期](TB-JA000047662.json)與[東京站後期](../climate/TN-JA000047662.json)的一月均溫分別為 5.09 °C 與 5.85 °C，各有 30 個有效年份。依表列值計算，後期高出 0.76 °C。比較前請用 `paired_id` 找後期卡片，核對 `station` 與 `month`，並列出兩期 `years_used`。表列值已取整到小數第二位，差值可能有約 0.01 °C 的取整誤差。

從後期每一度格擇一站的 2,740 站中，保留前期 12 個月都各有至少 27 個有效年的 1,621 站。排除缺測及品質旗標非空白的月值。按曆月平均後採半偶取整，沒有補值。位置採測站目錄，無法保證歷來從未遷站。站號前兩碼依 NOAA 國別表，非 ISO。涵蓋率並不均勻，不能直接把這些站平均當成全球氣溫。

兩期取自同一版 NOAA NCEI GHCNm v4 QCF 均一化月均溫，不能作為兩項獨立觀測來源。只比較兩期無法判斷逐年趨勢或歸因。資料為本站教學用衍生統計，未經 NOAA 認證，也沒有套用官方氣候常年值的完整規範。

## 來源與使用

[NOAA NCEI 產品說明及建議引用](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-monthly) · [原始格式與使用說明](https://www.ncei.noaa.gov/pub/data/ghcn/v4/readme.txt) · [Menne et al. (2018)](https://doi.org/10.1175/JCLI-D-18-0094.1)

上游提供免費下載並按現況供應，不保證適用性。此處只發布自行計算的摘要及測站識別資訊。使用時請保留出處、版本、作者與處理方式。未將原始逐年觀測另行授權為 CC0，也未轉載原始壓縮檔。

## 重建與獨立核對

從本資料夾以 Python 3 執行下列命令。上游 latest 檔會更新，必須取得與 provenance.json 相符的原始壓縮檔，版本不同應重新複核兩期資料。重建前先在乾淨工作分支確認沒有過期檔案。

```sh
python3 derive.py /path/to/ghcnm.tavg.latest.qcf.tar.gz
python3 audit.py /path/to/ghcnm.tavg.latest.qcf.tar.gz
```

核對程式另行讀取定長紀錄，使用有理數重算，檢查所有配對站兩期的 CSV、JSON、經緯度、海拔、月份、均溫與有效年數。
