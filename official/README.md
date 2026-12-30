# 用官方資料製圖

## 第七階段官方原表與製圖

[查詢 65 項指標](https://hch-stack.github.io/GeoTeachAI/official/index.html) · [AI 精簡索引](https://hch-stack.github.io/GeoTeachAI/official/finder.json)

[從首頁查資料與製圖](https://hch-stack.github.io/GeoTeachAI/official/start.html) · [自動查證與 Python 製圖](https://hch-stack.github.io/GeoTeachAI/official/flow.md) · [下載 Python 工具包](https://hch-stack.github.io/GeoTeachAI/official/flow.zip)

240 份不同的官方下載檔可重建 347 份年度統計表，共 85,722 筆。原檔數不等於獨立觀測來源數。臺灣鄉鎮市區涵蓋 2018 至 2025 年戶籍統計及 2023 至 2025 年九種作物，世界銀行新增指標涵蓋 2018 至 2023 年。請依各表記載的提供者、授權、年份與限制引用。未列出的鄉鎮不得當作零。

先查 finder.json，依指標讀取分組 JSON，再查年份及地區。只有在資料符合需求時才回傳 map。跨年比較限同指標，同年不同指標只看共同地區，第一項上圖。若需重建，將 choose.py、convert.py、local_tw.py 放在同一資料夾，從空目錄執行下例。

```sh
python choose.py '2025年臺灣鄉鎮市區香蕉全年收量' --compare '2023年臺灣鄉鎮市區香蕉全年收量' --verify
```

維護者可在倉庫根目錄執行 `python official/recheck.py`，每份原檔只下載一次，逐表重建並比對。另以 `python official/stations.py` 核對 NOAA 17 站氣候統計。這些檢查無法取代[獨立來源查證](https://hch-stack.github.io/GeoTeachAI/official/crosscheck.md)。部分農業資料在不同平台有公斤級差異，請看個別表的 limit。

## 原有縣市及世界土地利用範例

教師可先下載下表任一 CSV，交給自己的 AI 或匯入地理製圖工坊。13 份檔案共 1,408 筆，每份均為單一指標、單一年份。若 AI 無法連網或執行程式，可直接提供下載連結，不可聲稱已經查證原站。

| 下載 CSV（年份） | 指標及範圍 | 原始資料 |
|---|---|---|
| [2022](https://hch-stack.github.io/GeoTeachAI/official/taiwan2022.csv)、[2023](https://hch-stack.github.io/GeoTeachAI/official/taiwan2023.csv)、[2024](https://hch-stack.github.io/GeoTeachAI/official/taiwan2024.csv)、[2025](https://hch-stack.github.io/GeoTeachAI/official/taiwan.csv) | 刑案發生率，22 縣市，件／十萬人口 | [內政部統計處 103351](https://data.gov.tw/dataset/103351) |
| [2021](https://hch-stack.github.io/GeoTeachAI/official/income2021.csv)、[2022](https://hch-stack.github.io/GeoTeachAI/official/income2022.csv)、[2023](https://hch-stack.github.io/GeoTeachAI/official/income.csv) | 綜所稅申報每戶平均總所得，22 縣市，千元／納稅單位 | [財政部財政資訊中心 17963](https://data.gov.tw/dataset/17963) |
| [2020](https://hch-stack.github.io/GeoTeachAI/official/world2020.csv)、[2021](https://hch-stack.github.io/GeoTeachAI/official/world2021.csv)、[2022](https://hch-stack.github.io/GeoTeachAI/official/world.csv) | 可耕地占土地面積，206 個經濟體，% | [世界銀行 WDI／FAO](https://data.worldbank.org/indicator/AG.LND.ARBL.ZS) |
| [2020](https://hch-stack.github.io/GeoTeachAI/official/forest2020.csv)、[2021](https://hch-stack.github.io/GeoTeachAI/official/forest2021.csv)、[2022](https://hch-stack.github.io/GeoTeachAI/official/forest2022.csv) | 森林占土地面積，212 個經濟體，% | [世界銀行 WDI／FAO](https://data.worldbank.org/indicator/AG.LND.FRST.ZS) |

## 如何比較

- 看同一指標的變化，從 `same_indicator` 選另一年，核對時間口徑、地區、單位和兩圖的圖例。各年份的分組若不同，同一顏色不能直接比較。百分比相減是百分點，所得以名目金額表示，沒有校正通膨。刑案受理與統計方式可能改變，跨年差異不足以推論治安趨勢。
- 看同一年不同指標，從 `same_year` 選同一空間尺度的資料。臺灣 2022、2023 年各有 22 縣市可比。世界 2020 至 2022 年每年各有 205 個經濟體同時具備可耕地與森林占比。以地區碼取交集，不可按列順序拼接或把缺值補零。
- 兩項指標同時偏高不代表其中一項造成另一項。兩個世界指標都源於 FAO，不能作為彼此獨立查證的依據。

## 給 AI 與維護者

先讀 [sources.json](https://hch-stack.github.io/GeoTeachAI/official/sources.json) 確認年份、單位、原欄位、限制及授權。若題目不符請明說。下載 [convert.py](https://hch-stack.github.io/GeoTeachAI/official/convert.py)，僅需 Python 3.9 以上，不需金鑰或額外套件。在沒有同名輸出檔的資料夾依需求選一行執行。

```sh
python convert.py taiwan
python convert.py income
python convert.py world
python convert.py world2021
python convert.py forest2022
```

程式直接讀取官方原始 CSV 或 JSON，只連到清單指定的官方下載網址。指令名稱為對應 CSV 檔名去除 .csv，也可用 `python convert.py --help` 查閱。可以加 `--input 原始檔` 以離線核對同一來源，或用 `-o 新檔名.csv` 修改輸出檔名。連線失敗、資料變動、欄位不符、地名重複或輸出檔已存在都會停止。若原檔更新，先核實修訂原因，再由維護者重建範例及檢核資料。

- 刑案發生率取民國 111 至 114 年各年度整年列，依機關別對應縣市。不加總月份，不含總計與署所屬機關。這不是居民受害機率，無法僅據此評斷治安。
- 所得取民國 110 至 112 年「平均數」。檢查各縣市納稅單位加總，並以總所得除以納稅單位核對，原表四捨五入容許相差半千元。資料未含政府移轉支出、免稅或分離課稅所得等，不能代表個人薪資或家庭可支配所得。
- 國際資料取世界銀行 WDI 2020 至 2022 各年值，已用同指標的三年合併查詢比對各年查詢。核對單頁完整性，排除區域合計、缺值及無法配對本站界線的項目。可耕地（AG.LND.ARBL.ZS）包括部分休耕地，不含永久作物用地，不能解讀成農業產量。森林（AG.LND.FRST.ZS）不包含果園、農林複合經營系統中的樹木及都市公園與花園，不能解讀為衛星樹冠覆蓋率。
- 官方範例用 SHA-256 核對按地區排序的原值字串二維陣列，採 UTF-8、無空白 JSON、保留非 ASCII 字元。另記錄原檔和製圖 CSV 的校驗值。原檔時間戳變動不代表指標一定改變。以上屬同源重現，並未取得另一個獨立觀測來源。

## 轉換其他官方 CSV

自行確認原始單位允許取用與分享，下載成 UTF-8 逗號分隔檔。建議先試以下例子，將上表的 taiwan.csv 以指定欄位重新輸出。

```sh
python convert.py csv --input taiwan.csv --scope county --area 地區 --period 年份 --value 數值 --year 2025 --title '刑案發生率（按機關別）' --unit '件／十萬人口' --kind 強度 --source 內政部統計處 --url https://data.gov.tw/dataset/103351 -o demo.csv
```

`--scope county` 要求臺灣縣市完整名稱，`--scope world` 要求本站世界底圖支援的三碼代號。欄名由 `--area`、`--period`、`--value` 指定，年份欄用四位西元年。每年每區只保留一列，不要放月資料或總計。單檔上限 8 MiB。數值應為十進位數字，不含千分位符號。百分比設為 `--kind 百分比 --unit '%'`，數值為 0 到 100，總量須非負，強度須明列分母或單位。通用模式只查結構、數值及地名，不能替老師背書資料來源或授權，原表若需轉換口徑必須另行處理。

## 讓 AI 選擇資料

可直接閱讀 [route.json](route.json)，也可下載 [choose.py](choose.py) 在可連網的 Python 3 環境執行。只需標準函式庫。輸入正式名稱或 [中文目錄](../studio/zh.html) 的完整圖名。指標定義和尺度仍須對照原表。

```sh
python choose.py '2022年全球森林占土地面積' --compare '2020年全球森林占土地面積'
python choose.py '2023年臺灣縣市綜所稅申報每戶平均總所得' --compare '2023年臺灣縣市刑案發生率（按機關別）'
python choose.py '2022年亞洲實測年降水量' --topic 降水
```

回傳 snapshot 或 builtin 才有直接網址。clarify 需追問，stop 表示配對不成立，verify_external 僅列候選原站，不能直接引用。對候選來源先核實原表與再利用授權，再按上述格式轉檔。無法執行程式可直接讀取靜態 JSON 和下載 CSV。原值節錄不提供即時更新保證。

要直接取用官方原表，可把 choose.py 與 convert.py 存在同一資料夾，於空目錄執行上面的第一或第二條指令並加上 `--verify`。程式會下載核准的原始資料、重新轉檔、逐份檢查筆數及內容校驗值後才寫出 CSV。官方修訂或讀取失敗即停止。未加此選項時只查目錄。

## 上列原有範例引用

臺灣兩份原表標示免費，適用[政府資料開放授權條款第 1 版](https://data.gov.tw/license)。重製請註明提供機關、資料集名稱與編號、年份及 GeoTeachAI 節錄與欄名整理。

國際原表為 The World Bank, World Development Indicators, AG.LND.ARBL.ZS, Arable land (% of land area), and AG.LND.FRST.ZS, Forest area (% of land area), FAOSTAT, FAO electronic files and website, Food and Agriculture Organization of the United Nations (FAO). GeoTeachAI 節錄並轉換為製圖 CSV。適用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 及[世界銀行附加條款](https://data.worldbank.org/summary-terms-of-use)，保留完整署名、修改及來源說明，勿暗示原機關背書。其他資料庫與上游原始資料另核。
