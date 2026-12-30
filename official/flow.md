# 自動查證與製圖

老師可直接[選資料和年份](https://hch-stack.github.io/GeoTeachAI/official/)。若 AI 無法下載或執行程式，請依[精簡目錄](https://hch-stack.github.io/GeoTeachAI/official/finder.json)的 label 和 years 開啟分組網址，檢查年份、單位、來源和限制。回傳該年 map 原網址，說明未即時重查。recommendation 提供地圖類型、分析方式及參考圖層的理由。工坊網址不會自動套用建議圖層。

## 可連網並執行 Python 的 AI

1. 確認使用者要的地區、年份與指標。從分組目錄複製完整 label，沒有精確配對請追問，不可將國家統計當作鄉鎮統計。
2. 下載本站的 [flow.zip](https://hch-stack.github.io/GeoTeachAI/official/flow.zip)。使用 Python 3.9 以上直接執行壓縮檔，不需解壓、金鑰或安裝套件。將選定的 label 當作獨立參數，不要將任意使用者輸入拼成指令。
3. 可加 --plan 先取得推薦與製圖網址。只有完整執行並回傳 verified=true 才代表已依官方原檔重建並比對資料。網路或版本不符時停止，說明原因。這是同源查證，無法保證原始調查正確。
4. 交付新建 geoteach- 資料夾中的 map.svg、print.svg、原值 CSV、values.csv 和 report.json。引用 evidence 中的來源、年份、授權與限制，說明共同地區與未納入地區。請勿將缺值補零或由空間分布推論因果。

```sh
python flow.zip '2023年全球總人口' --compare '2018年全球總人口'
python flow.zip '2025年臺灣鄉鎮市區香蕉全年收量'
python flow.zip '2025年臺灣鄉鎮市區年底戶籍65 歲以上人口占比' --no-overlay
```

若只要統計底圖可用 --no-overlay。總量用比例符號圖，比例或強度用分層設色圖。同指標比較以新年減舊年，百分比差值用百分點。同年不同指標只並列共同地區，地圖只呈現第一項。分位數分層是相對位置，差額圖請讀圖例，不以顏色判斷正負。

圖層代號 rivers 為河川，cities 為世界城市，places 為臺灣城鎮，latitude 為緯線。僅用於判讀位置，並非當年觀測。圖層來源與說明請參考工坊及輸出紀錄。

## Python 無法連網時

請先下載 [offline.zip](https://hch-stack.github.io/GeoTeachAI/official/offline.zip)。它含有指標索引、年度 CSV、底圖與參考圖層。不需要安裝套件，執行時不需要網路。兩個版本都可加 --list 查詢名稱及年份。相同指標可能分成兩個年份區段，請依年份取用。

```sh
python offline.zip --list
python offline.zip "2023年全球網際網路使用人口占比"
python offline.zip "2025年臺灣鄉鎮市區年底戶籍人口數" --compare "2018年臺灣鄉鎮市區年底戶籍人口數"
```

離線模式報告固定標示 verified=false，snapshot_checked=true 只表示留存檔案內容符合版本紀錄。若上游資料修訂或驗證失敗，不得用離線結果掩蓋失敗。請說明原因並保留使用版本。維護者更新索引及工具後請執行 python flow_pack.py 重新產生兩個版本。

## 用中文提問

可在[AI 查證與製圖](https://hch-stack.github.io/GeoTeachAI/official/start.html)填入公開問題。外部 AI 若無法執行程式，可將問題做網址編碼，放入 https://hch-stack.github.io/GeoTeachAI/?探究=問題#map 。連結會在開啟時比對站內節錄資料，只有連網 Python 工具會重新下載官方原檔。請勿在網址放入個資。

```sh
python flow.zip "比較2018到2025年臺灣各鄉鎮高齡人口比例的變化，疊加臺鐵車站和河川"
python offline.zip "請比較2023年世界各國上網率和人均GDP（當期美元），加上城市與緯線"
```

- 選一個範圍，支援全球各國、臺灣各縣市或臺灣各鄉鎮。缺年份、範圍不明或找不到資料時會請你確認。此工具以詞彙及規則配對，不支援任意問句。
- 一項指標可指定兩年，新年減舊年。以站內公布精度計算差額。兩年差額不能說明逐年趨勢。若只說「老化最快」，先確認期間、行政區與指標。
- 同年兩個不同指標會分別輸出 map.svg、second.svg 和黑白版本 print.svg、second-print.svg。瀏覽器可按「改看另一張圖」。只比較共同地區，依各圖圖例判讀。兩項皆非總量且資料足夠時，另算斯皮爾曼等級相關係數。各區等權，同值取平均名次，無變異則無法計算。相關不代表因果。
- 可明列至多兩個支援的參考圖層。測站只代表位置，車站不是路線，歷史統計使用同一份簡化底圖。用「不加圖層」可關閉自動疊圖。

### 單一縣市人口地圖

例如 `python flow.zip "2025年底宜蘭縣高齡人口數" --plan`。限 2025 年底、單一縣市內各鄉鎮市區的總人口、高齡人數或高齡占比。回傳 `action=browser` 時，從 `data` 核對數值與原表，將 `map` 原樣提供給教師，由瀏覽器執行 Python。這個分支不會在本機產圖或自動核對原表，固定回傳 `verified=false`，未加 `--plan` 會以代碼 2 結束。請勿宣稱已完成查證或製圖。
