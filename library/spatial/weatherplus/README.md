# 亞洲氣候圖補充與缺口查核

[十站目錄](index.json) · [烏蘭烏德各月值](WX-RSM00030823.json) · [版本與來源](provenance.json) · [未納入的候選站與每月有效年數](screen.json)

沿用[氣候圖方法與引用規範](../weather/README.md)。十個新增測站均在俄羅斯亞洲部分，僅代表各站。英文站名依 NOAA 原始標示。1991–2020 年，每個年月需要所有日期的降水量、日最高與日最低氣溫同時通過檢查，含閏日。十二個月分別須有至少 27 個合格年份。雨日採降水至少 1 mm，含雪水當量。十站共 102,442 個有效測站日、120 筆月摘要，使用另寫的逐日演算法核對。兩項檢查同源，非第二套觀測。

本輪另查南美洲 87 站與非洲 98 站，均有至少一個月份不足 27 年。這是對所查樣本的判定，不能推論全洲皆無合格測站。screen.json 的 valid_years 自 1 月至 12 月分列每月完整年份數。檔案缺漏可能來自彙整或通報，不能解讀為無降水。

[NOAA GHCN-Daily 站檔](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/)檔名為站號加 .dly。使用 [NOAA 測站表](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt) 與對應版本原檔，在本目錄執行以下命令。screen.py 僅在查驗未納入的 185 個站時需要。若原始檔案變動，須另行核對版本。

```sh
python3 make.py /path/to/inputs
python3 audit.py /path/to/inputs
python3 screen.py /path/to/inputs
```

引用 Menne et al. (2012), [NOAA GHCN-Daily v3](https://doi.org/10.7289/V5D21VHZ)，[方法](https://doi.org/10.1175/JTECH-D-11-00103.1)。請保留署名與版本。僅收錄教學衍生摘要，並未取得所有國家原始日資料的再授權。
