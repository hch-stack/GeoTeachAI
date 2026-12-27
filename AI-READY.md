# GeoTeachAI 永久資料規範

每次新增、修訂或重新發布可製圖資料，均須通過以下八項檢查。優先保留知識正確性，缺證據時停止製圖，保留查證路徑。全站維持免費，追蹤檔案合計不得超過 300 MB，大型影像只提供合法服務入口。

| 必備項目 | 發布條件 |
|---|---|
| 1. 統計數值 | 固定表的 rows、count 與 CSV 逐列一致，保留原值、年期、缺值及異常說明。即時查詢須標 live，列出預期筆數及驗證方法，失敗即停。只有來源連結不能列為資料包。 |
| 2. 行政區界線 | 需要底圖時內附 boundaries，記錄來源、版本或比例尺、投影、座標方向、授權、配對規則與未配對代碼。未配對不可補零。無需界線時留空，不推造地理位置。 |
| 3. 欄位與單位 | fields、unit、period、limit 要能判斷地區、年度、尺度、分母和資料限制。不得平均地區比率取代加總分子分母。 |
| 4. 官方或原始來源 | source 與 credit 能回到發布者，區分本站快照、即時查詢與獨立複核。同源入口不能當成兩份證據。記錄差異，不默默修正原值。 |
| 5. 授權 | terms 及底圖各自標註權利與署名，免費查詢不推定可轉載。未核實重製權的資料只提供來源或連線指引。 |
| 6. 推薦分析方法 | 每個 routes 項目附 analysis。核對問題後再選圖，允許提出其他方法，避免混用不同範圍或口徑。相關性不能作為因果證據。 |
| 7. Python 製圖 | 提供 python、command、含參數的圖號和可重現的程序。執行前審閱程式，資料列不可執行。檢查版本、筆數與配對，揭露限制，禁止假稱已執行或查證。 |
| 8. 瀏覽器備援 | 每張圖有相符的 routes[].url。無法執行 Python 時回傳原網址。讀不到資料包時改由教師下載上傳，問題無相符設定就說明缺口。 |

## 教師和 AI 使用

把 https://hch-stack.github.io/GeoTeachAI/api/ready.json 和問題貼給 AI。也可以在資料卡複製單份網址，或下載 JSON。先找到 topics 的主題頁，再開啟 items 的 packet。看 routes 中的 title、params 和 number。題意不明時先確認必要條件。

例如要畫臺中市 2025 年底各區高齡人口比例，下載並審閱 [geoteach.py](geoteach.py)，用 Python 3.9 以上執行下列指令。第一行列出選項，第二行產生 C49-1.svg。無須安裝套件或申請金鑰。

```sh
python geoteach.py C49
python geoteach.py C49 1
```

工作資料夾中若有原始 C49.json 就離線讀取，否則從 GitHub Pages 下載。檔案不可重新排版，版本不同會拒絕繪圖。只需查證數據也可以自行用 Python 讀 JSON。繪圖座標不適合量距。連線資料 R3901 須另取 IBGE 回應，核對 27 個單位，不能用小計推算州排名。

## 維護與驗收

修改來源、CSV、chart.py、ready.py 或 runner.part 後，執行 python build.py 重建。不可手改 geoteach.py 和 api/ready。執行 python -m unittest discover、python quality.py 及 python verify.py。審查者另須實際核對來源、授權、單位及分析適用性，自動測試只驗證資料一致性和可重現性。
