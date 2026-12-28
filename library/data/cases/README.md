# 地理試算案例

[六表目錄](index.json) ｜ [外部來源、查詢參數與授權](../../resources/index.json)

| 表格 | 可以驗算什麼 | 判讀界線 |
|---|---|---|
| [河段](CASE-RIVER.csv) | 各段沿線長除以端點距離 | USGS NLDI 上游主流 10 km 查詢傳回完整線段，不要把總長當成查詢半徑。僅保存衍生指標。採半徑 6371.0088 km 球面，長度四捨五入至 0.0001 km。 |
| [地質年代](CASE-PERIOD.csv) | 由老到新的年代差 | Macrostrat 回應含多套尺度，只取 timescale_id 3 的 period。 |
| [地形](CASE-RELIEF.csv) | 剖面樣點的最高、最低及差值 | 依 [NOAA ETOPO 2022 剖面](../../spatial/nature/README.md) 重新計算。高差受取樣間隔與剖面選線影響。 |
| [冰川](CASE-GLACIER.csv) | RGI 7.0 分區冰川面積、單元數及其比值 | 分區不能當成國界。面積為取整值。 |
| [畜牧](CASE-HERD.csv) | 臺中市政府農業局 2025 年家畜市列減 29 區合計 | 豬的市列 83,337 頭，區列合計 82,738 頭，差 599 頭。無法據此判斷差異原因。不要拿區列製圖。 |
| [宗教](CASE-FAITH.csv) | 比較全體常住人口與實際回答者兩種分母 | 英格蘭九區及威爾斯 2021 普查，TS030 的 rgn 表，未填答不等於無宗教。 |

數值之來源、署名與使用限制隨每張表提供。ONS 資料依 [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)，RGI 與 Macrostrat 資料依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。臺中市資料依政府資料開放授權條款第 1 版。

在此目錄執行 `python audit.py` 可離線核對表格、合計及剖面。要對照上游檔案，先將來源目錄的 EXTG02、07、10、11、15 之 url 內容另存於倉庫外，檔名依序用 2、7、10、11、15。執行 `python audit.py 下載目錄` 逐表驗算，或使用 `python build.py 下載目錄` 重建。未指定路徑的 build.py 會直接讀上游。若與 [既有摘要](pins.json) 不符，須先逐表審核版本、授權及欄位變更。
