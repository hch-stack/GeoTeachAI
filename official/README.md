# 用官方資料製圖

教師可先下載下表任一 CSV，交給自己的 AI 或匯入地理製圖工坊。三個檔案均為單一指標、單一年份。若 AI 無法連網或執行程式，可直接提供下載連結，不可聲稱已經查證原站。

| 下載試算檔 | 指標及範圍 | 原始資料 |
|---|---|---|
| [taiwan.csv](https://hch-stack.github.io/GeoTeachAI/official/taiwan.csv) | 2025 年刑案發生率，22 縣市，件／十萬人口 | [內政部統計處 103351](https://data.gov.tw/dataset/103351) |
| [income.csv](https://hch-stack.github.io/GeoTeachAI/official/income.csv) | 2023 年綜所稅申報每戶平均總所得，22 縣市，千元／納稅單位 | [財政部財政資訊中心 17963](https://data.gov.tw/dataset/17963) |
| [world.csv](https://hch-stack.github.io/GeoTeachAI/official/world.csv) | 2022 年可耕地占土地面積百分比，206 個經濟體，三碼配對 | [世界銀行 WDI／FAO](https://data.worldbank.org/indicator/AG.LND.ARBL.ZS) |

## 給 AI 與維護者

先讀 [sources.json](https://hch-stack.github.io/GeoTeachAI/official/sources.json) 確認年份、單位、原欄位、限制及授權。若題目不符請明說。下載 [convert.py](https://hch-stack.github.io/GeoTeachAI/official/convert.py)，僅需 Python 3.9 以上，不需金鑰或額外套件。在沒有同名輸出檔的資料夾依需求選一行執行。

```sh
python convert.py taiwan
python convert.py income
python convert.py world
```

程式直接讀取官方原始 CSV 或 JSON，僅連到三個預先指定的下載網址。可以加 `--input 原始檔` 以離線核對同一來源，或用 `-o 新檔名.csv` 修改輸出檔名。連線失敗、資料變動、欄位不符、地名重複或輸出檔已存在都會停止。若原檔更新，先核實修訂原因，再由維護者重建範例及檢核資料。

- 刑案發生率取民國 114 年整年列，依機關別對應縣市。不加總月份，不含總計與署所屬機關。這不是居民受害機率，無法僅據此評斷治安。
- 所得取民國 112 年「平均數」。檢查各縣市納稅單位加總，並以總所得除以納稅單位核對，原表四捨五入容許相差半千元。資料未含政府移轉支出、免稅或分離課稅所得等，不能代表個人薪資或家庭可支配所得。
- 國際資料只取 WDI 指標 AG.LND.ARBL.ZS 的 2022 年值。核對單頁完整性，排除區域合計、缺值及無法配對本站界線的項目。土地包括部分休耕地，不含永久作物用地，不能解讀成農業產量。
- 官方範例用 SHA-256 核對按地區排序的原值字串二維陣列，採 UTF-8、無空白 JSON、保留非 ASCII 字元。另記錄原檔和製圖 CSV 的校驗值。原檔時間戳變動不代表指標一定改變。以上屬同源重現，並未取得另一個獨立觀測來源。

## 轉換其他官方 CSV

自行確認原始單位允許取用與分享，下載成 UTF-8 逗號分隔檔。建議先試以下例子，將上表的 taiwan.csv 以指定欄位重新輸出。

```sh
python convert.py csv --input taiwan.csv --scope county --area 地區 --period 年份 --value 數值 --year 2025 --title '刑案發生率（按機關別）' --unit '件／十萬人口' --kind 強度 --source 內政部統計處 --url https://data.gov.tw/dataset/103351 -o demo.csv
```

`--scope county` 要求臺灣縣市完整名稱，`--scope world` 要求本站世界底圖支援的三碼代號。欄名由 `--area`、`--period`、`--value` 指定，年份欄用四位西元年。每年每區只保留一列，不要放月資料或總計。單檔上限 8 MiB。數值應為十進位數字，不含千分位符號。百分比設為 `--kind 百分比 --unit '%'`，數值為 0 到 100，總量須非負，強度須明列分母或單位。通用模式只查結構、數值及地名，不能替老師背書資料來源或授權，原表若需轉換口徑必須另行處理。

## 引用

臺灣兩份原表標示免費，適用[政府資料開放授權條款第 1 版](https://data.gov.tw/license)。重製請註明提供機關、資料集名稱與編號、年份及 GeoTeachAI 節錄與欄名整理。

國際原表為 The World Bank, World Development Indicators, AG.LND.ARBL.ZS, Arable land (% of land area), FAO electronic files and website, Food and Agriculture Organization of the United Nations (FAO). GeoTeachAI 節錄並轉換為製圖 CSV。適用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 及[世界銀行附加條款](https://data.worldbank.org/summary-terms-of-use)，保留完整署名、修改及來源說明，勿暗示原機關背書。其他資料庫與上游原始資料另核。
