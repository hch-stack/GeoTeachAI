# 同一座山，兩套 CO₂ 觀測

[下載 411 個月的配對值和來源](independent.json) · G-GE5105 年內起伏、G-GE5106 一月去季節變化

**問學生一個問題。兩個團隊在同一座山上量測，結果一定相同嗎？** 看夏威夷茂納羅亞觀測站（MLO）2021 年的月濃度。單位是 ppm，差值為 NOAA 減 Scripps。

| 月份 | NOAA | Scripps | 差值 |
| --- | ---: | ---: | ---: |
| 1 月 | 415.49 | 415.15 | +0.34 |
| 5 月 | 419.09 | 418.95 | +0.14 |
| 9 月 | 413.26 | 412.93 | +0.33 |

兩者都呈現從 1 月到 5 月上升、5 月到 9 月下降。這是單站同月比較，不能拿來代表全球平均。兩套儀器觀測同一大氣，資料來自獨立團隊，數列仍高度相關。

## 怎麼知道觀測是獨立的？

[NOAA 說明](https://www.noaa.gov/news-release/carbon-dioxide-now-more-than-50-higher-than-pre-industrial-levels)指出該機構在 1974 年 5 月開始自行量測。[Scripps 研究說明](https://scrippsco2.ucsd.edu/research/atmospheric-co2/)也確認兩個計畫在同一站並行。NOAA 檔案明載 1958 年 3 月至 1974 年 4 月採自 Scripps，這段不能當成雙來源。

## 如何重算？

1. 下載 [NOAA GML 月表](https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt) 和 [Scripps 月表](https://keelinglabsites.ucsd.edu/websitedataco2/monthly_in_situ_co2_mlo.csv)。按年、月配對 1991 至 2025 年的 420 個月。NOAA 本次下載回應 503，使用原資料卡 SHA-256 相符的保存版本。兩份來源的版本指紋見 JSON。
2. 排除 2022 年 11 月至 2023 年 7 月的火山中斷、移站與恢復期間共 9 個月。只保留 NOAA 觀測日數為正、標準差及不確定度非負的月份。Scripps 限站碼 MLO，第 5、6 欄都須有效，不使用補值欄。
3. NOAA 第 4 欄減 Scripps 第 5 欄。411 個月平均差 +0.281 ppm，平均絕對差 0.286 ppm，最大絕對差 0.88 ppm。兩者校正、採樣時刻和月值處理不同。差距不能判定誰量得準，不可直接平均取代原值。
4. G-GE5106 僅列各年 1 月。排除 2023 年 1 月後，共 34 組。NOAA 第 5 欄與 Scripps 第 6 欄去季節值的平均絕對差為 0.187 ppm。這是不同處理方法產出的比較，未驗證兩套處理方法等價。

**注意版本。** 2022 年 5 月的 NOAA 新聞稿列 420.99 ppm，這份 NOAA 月表為 420.97 ppm。請保留版本資訊，以同一版月表計算。

資料取自 NOAA GML（Lan、Tans、Thoning，Trends in atmospheric carbon dioxide）與 Scripps CO₂ Program，Scripps Institution of Oceanography at UC San Diego（Keeling 等，2001，SIO Reference Series 01-06）。Scripps 依[資料頁](https://scrippsco2.ucsd.edu/data/primary-mauna-loa-co2-record/)採 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。GeoTeachAI 擷取配對月份並計算差異。
