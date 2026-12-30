# 同一個數字，怎麼知道有沒有第二份證據？

[可供 AI 讀取的結果](crosscheck.json) · [重算程式](crosscheck.py)

## 美國 2020 年 4 月 1 日的人口

美國人口普查局在同一日期、同一全國常住人口範圍有兩套不同產製方式。它們由同一機關發布，估計方法獨立。另有一次獨立抽樣，可檢查普查涵蓋情形，但調查母體有別。

|證據|得到什麼|可以怎麼解讀|
|---|---|---|
|[2020 Census](https://www.census.gov/newsroom/press-releases/2021/2020-census-apportionment-results.html)|50 州加華盛頓特區常住人口 331,449,281 人|採 resident population，勿混入用於分配席次的海外人口。|
|[人口分析 DA](https://www.census.gov/newsroom/press-releases/2020/2020-demographic-analysis-estimates.html) 與 [2020 年 12 月版表一](https://www2.census.gov/programs-surveys/popest/tables/2020/2020-demographic-analysis-estimates/table-1.xlsx)|低、中、高情境各為 330,730、332,601、335,514 千人|在普查結果公布前，以出生死亡、國際遷移、Medicare 等記錄獨立估算。普查值介於高低情境，較中情境少約 115 萬人。情境範圍沒有信賴區間的意義，差額也不能視為漏計人數。|
|[普查後抽樣調查 PES](https://www.census.gov/newsroom/press-releases/2022/2020-census-estimates-of-undercount-and-overcount.html)|全國淨涵蓋誤差 −0.24%，標準誤 0.25 個百分點，與零無顯著差異|另抽樣訪查後與普查紀錄比對。排除集體居住處所及阿拉斯加偏遠地區，不可把此百分比乘上全國常住人口修正普查值，也不能據此推論州別差異。|

以上只示範全國統計的查證方法。不可代替其他年份、各州資料或世界銀行年中人口。美國資料取自 U.S. Census Bureau，GeoTeachAI 節錄及計算。

## 臺灣年末人口統計

將[戶政司 77132](https://data.gov.tw/dataset/77132) 的本站分齡節錄依縣市加總，對照[內政部統計處 14229](https://data.gov.tw/dataset/14229) 官方 CSV 及本站縣市節錄。2022 至 2025 年每年 368 鄉鎮市區，22 縣市 × 4 年 × 2 指標共 176 值，均與年度及十二月列一致。兩表同屬戶籍統計，僅能核對加總、分母與轉錄，不能證明實住人口或獨立觀測吻合。

- 扶養比以 0–14 歲及 65 歲以上人口合計除以 15–64 歲人口，再乘 100。
- 老化指數以 65 歲以上人口除以 0–14 歲人口，再乘 100。它可以大於 100，不能拿來當高齡人口占比。
- 先加總人口再計算，最後四捨五入至小數點後兩位。每年檢查代碼、名稱、分齡合計及縣市筆數。臺灣資料依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)整理。

## 重新核對

從完整倉庫根目錄執行，使用 Python 3 標準函式庫。

```sh
python -m unittest test_crosscheck
GEOTEACH_CROSSCHECK_LIVE=1 python -m unittest test_crosscheck
python official/crosscheck.py
```

第一行只檢查本站節錄與紀錄。第二行另從美國及臺灣下載八份原始頁面或檔案，與已存結果比較。第三行輸出新核對結果，不覆寫原有檔案。臺灣鄉鎮分齡採本站已存節錄，不會即時重抓。官方修訂、連線失敗或欄位變動時請停止引用並重查，不能把舊結果當成本次成功。這兩個例子無法替其他資料卡背書。

## 花蓮地震的震央能否只看一個數字？

[兩機構的計算結果與原表網址](earthquake.json) · [重新取用及核對](earthquake.py)

2024 年 4 月 3 日花蓮地震可同時參考美國 USGS 與德國 GFZ GEOFON 的震源解。兩個發布機構不同，震央約相距 9.55 公里、深度差 11 公里，並不表示有兩次主震。各機構可能共用地震站資料，分析方法與採用測站不同，不能認定原始觀測彼此完全獨立。請分別引用來源，保留各自的規模類型、時間及位置。這是震源比對示例，沒有將兩點當作兩個事件收錄。
