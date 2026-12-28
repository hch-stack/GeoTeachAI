# 四洲 17 站氣候圖資料

[測站目錄](index.json) · [達爾文 CSV](WX-ASN00014015.csv) · [達爾文有效年份及摘要](WX-ASN00014015.json) · [原檔指紋與出處](provenance.json)

以澳洲達爾文機場為例，1 月平均月降水量 470.73 mm，7 月 0.97 mm。比較兩月雨日及日高低溫時，也要看有效年份，該站 1 月有 30 年，7 月有 29 年。

這批資料是北美洲、歐洲、亞洲與大洋洲測站的教學選例。按地理位置歸類，夏威夷列入大洋洲。其他地區部分候選站無法通過完整度門檻，勿作全球平均或跨洲代表性推論。觀測未經均一化，站址、儀器及通報時間可能改變，不能單獨用於趨勢歸因。GHCN-Daily 與 GHCNm 月均溫系列的資料處理方式不同，日高低溫的中點也未必等於日均溫。

## 期間及算法

1. 1991–2020 年。以測站和年月分組，含閏日。只有降水、日最高、日最低三項在同一曆月逐日完整才採用該年月。每個月份需至少 27 個有效年份，四項統計共用同一組年份，見 JSON 的 years 及表內 years_used。
2. 按 [NOAA 欄位規範](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)，排除 -9999、品質旗標非空、來源空白、負降水、日最高低於日最低及溫度超出 −90 至 60 °C 的資料。溫度限量測旗標空白，降水限空白或 B、D、F、G 及記為零的微量 T，不以推定零補缺。
3. precip_mm 是逐月總降水量的多年平均（mm），包括固態降水的水當量。wet_days 是同月日降水至少 1 mm 的天數平均，並非降雨機率。tmax_C、tmin_C 分別為每日最高及最低氣溫先按月平均，再按年份等權平均（°C）。各值四捨五入至小數點後兩位。

## 來源、重建及查核

引用 Menne et al. (2012), [Global Historical Climatology Network – Daily v3](https://doi.org/10.7289/V5D21VHZ), NOAA NCDC，所選 17 站 PRCP、TMAX、TMIN，1991–2020，2026-12-28 UTC 存取。另見 [Menne et al. (2012) 論文](https://doi.org/10.1175/JTECH-D-11-00103.1) 與 [NCEI 使用限制](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ncdc:C00861)。本站公布自行計算的摘要，請保留引註，未轉載逐日原始觀測或替其另授權。

將 [NOAA 測站表](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt) 及各卡 source 所列 .dly 放入同一外部目錄，於此處執行下列命令。NOAA 會更新檔案，若雜湊不同需先重新審查來源版本。

```sh
python3 make.py /path/to/inputs
python3 audit.py /path/to/inputs
```

獨立算法以日曆逐日列舉，採分數驗算全部 183,633 個有效測站日彙成的 204 筆月摘要，核對 CSV、JSON、年份及精度。屬同源複算。
