# GeoTeachAI 自主探索與 RustGIS 試驗

## 維護資料入口

在倉庫根目錄執行 `python build.py`，再執行 `python -m unittest discover`、`python quality.py` 和 `python verify.py`。維護常用說法時請編輯 explore.py 的 TOPICS。它只做關鍵字比對，沒有使用付費模型。找不到符合項目時回到全庫目錄。

[問題目錄](../explore/index.html)保留靜態連結。鄉鎮表按同年、同代碼連接兩份資料，逐筆檢查名稱、年齡加總、比率、出生減死亡與遷入減遷出。空間、時間或分母不一致時不要接表。表中兩個戶政資料集不能作為相互獨立的證據。測站極值按公布的月平均數列出並列月份。地形極值讀完全部分頁後取沿線樣點最高及最低，並列顯示第一點。

## 製圖網址

完整連結仍為標準網址。短連結僅供分享，相同的完整網址產生相同代碼。對 api/stat-all.json、核心資料的 charts、api/tables 各表的 routes 中既有 url，取完整網址 UTF-8 的 SHA-256 十六進位前 12 碼，查 go 目錄下前兩碼對應的 JSON，逐字確認移除網站前綴後的相對網址。不要以名稱推算或自行補參數。AI 可直接複製資料頁上的連結。若移除原圖表，舊代碼也應失效，避免改導至其他年份或指標。產生時會檢查重複代碼，測試比對所有分片與原目錄。網站只允許站內三種製圖路徑。

## RustGIS 環域驗證

獨立環境使用 Python 3.12 以上，安裝 rustgis==0.14.0 與 geographiclib==2.2。在根目錄執行 `python experiments/rustgis_probe.py`。使用 [OpenGeos RustGIS](https://github.com/opengeos/RustGIS) Python 原生套件，從 NOAA GHCN-Daily 的 27 個 WX 測站讀取經緯度，分別建立半徑 1、10、50 公里的環域。檢查站號、閉合、多邊形及各頂點到站心的 WGS84 測地距離。驗收門檻為每個頂點相對誤差小於 1%。

本次每組 27 個環域與 3,456 個頂點均通過。以 GeographicLib 的反算結果比對，最大絕對差顯示至小數點後六位公尺為 0.000000。這是相容性檢查，兩方可能採用相同測地演算法，並非獨立地面觀測。相鄰頂點間是近似弦線，未驗證邊中點、面積、跨換日線或極區。沒有測試 WebAssembly。測試環境原生函式庫約 175 MB，不放入 GitHub Pages。保留 Python 製圖，RustGIS 僅供離線檢查，教師與外部 AI 均無須安裝。
