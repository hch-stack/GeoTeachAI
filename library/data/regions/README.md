# 世銀區域年度比較

從 [區域目錄](index.json) 選地區，再開啟各表的 CSV 或 JSON。先確認兩地在同一年、同一欄都有值。例題可比較 [南亞](ZONE-SAS.csv) 與 [撒哈拉以南非洲](ZONE-SSF.csv) 的都市人口占比。兩地占比相減以百分點表示。都市人口的界定可能因地而異。

各表取自 [World Development Indicators 官方壓縮檔](https://databank.worldbank.org/data/download/WDI_CSV.zip) 的區域彙總列，每年一列，涵蓋 1990–2024 年。空白和 null 表示缺值。各指標的提供者、加權或加總方式、授權及壓縮檔摘要見 [來源說明](sources.json)。世銀資料表與世銀 API 來自同一資料庫，不能作為獨立佐證。

- 七個地理區域包括 EAS、ECS、LCN、MEA、NAC、SAS、SSF。世銀於 2025 年 7 月把阿富汗及巴基斯坦由 SAS 改列 MEA。比較歷史版本時需先查區域定義。
- 另列 WLD 世界、AFE 東部與南部非洲、AFW 西部與中部非洲。後兩者與 SSF 重疊，請勿將十表加總。區域代碼不對應國家界線。
- WDI 的人口、土地、供電與經濟數值可能採估計或加權方法，請查各欄定義。人均 GDP 以當年美元計，無法直接反映實質成長。

在本目錄執行以下命令。線上檔案會更新，摘要不符時需重新審查。壓縮檔日期取自 WDICSV.csv 的檔案時間。

```sh
python3 build.py /path/to/WDI_CSV.zip
python3 audit.py /path/to/WDI_CSV.zip
```

驗算直接比對原始表、CSV 與 JSON 的 3,500 格，含 3,414 個有效值與 86 個缺值。十項年度指標均在 WDISeries.csv 明列 CC BY-4.0。GeoTeachAI 依年份及地區選取欄位、轉置及翻譯，遵循[授權](https://creativecommons.org/licenses/by/4.0/)及[世銀使用條款](https://data.worldbank.org/summary-terms-of-use)。
