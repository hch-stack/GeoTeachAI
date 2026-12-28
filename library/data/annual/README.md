# 臺灣 368 鄉鎮市區人口登記年表

[2018–2025 目錄](index.json) · [2025 年 CSV](TWA2025.csv) · [2025 年 JSON](TWA2025.json) · [各月資料與處理說明](../taiwan/README.md)

試找出 2025 年自然減少、戶籍淨遷入的鄉鎮。先篩選 natural_change 小於 0，再取 net_moves 大於 0。人口規模影響人數，多寡不能直接當成發生率或宜居程度。

- 內政部戶政司[出生死亡月報](https://data.gov.tw/dataset/77140)與[後續月報](https://data.gov.tw/dataset/131138)按登記年加總。births 出生減 deaths 死亡為 natural_change 自然增減。登記年可能與實際發生年不同。
- [遷徙月報](https://data.gov.tw/dataset/77144)的 move_in 遷入含初設戶籍，減 move_out 遷出為 net_moves 淨遷移。未加另列的住址變更與行政區域調整。同一人可多次登記，戶籍變動不等同實際居住人口變化。
- code 請以八碼文字對應 [2025 年鄉鎮界線](../../../geo/town.json)，保留前導零。各年數值均為 12 個月登記數合計，單位人。GeoTeachAI 加工彙整，原表依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用，請保留機關、來源、期間與加工說明。
- 各卡 inputs 對應[原始檔清單](../taiwan/inputs.json)。在本目錄執行 `python3 build_annual.py` 重建，再以 `python3 test_annual.py` 逐欄比對各月 CSV 和年度 JSON、CSV。可加上原始快取目錄作為測試參數，用原始村里男女與遷移細項另算，並核對[出生胎別年表](https://data.gov.tw/dataset/152789)（2021–2025）及[死亡地點年表](https://data.gov.tw/dataset/127529)（2019–2025）。兩者是同機關跨表驗算，沒有獨立觀測佐證，其餘年度與遷移數未做跨年表核對。
