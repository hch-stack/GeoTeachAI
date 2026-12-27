# 共同維護

**教師**可在 [Issues](https://github.com/hch-stack/GeoTeachAI/issues) 提出問題。請提供資料編號、教學用途、原始機關網址、遇到的問題及日期。請勿附上學生作品、可辨識個人的位置、帳密或授權不明的附件。

**編輯者**請在分支內修改對應的 sources 檔案，保留既有編號。每筆只放 id、title、links 三欄。新編號不得重複。使用公開 HTTPS 網址，移除識別個人的參數、金鑰與限時簽章。同步更新 catalog.csv、index.json 的筆數及說明文件。

**送出變更**時請列出機構、更新版本、查閱日、授權依據、舊值或舊連結與改動原因。若有爭議，請並列來源，保留歷史紀錄，等其他維護者複核後再合併。

**授權範圍**　外部資料、圖資和標誌依各權利人的條款使用。本目錄不代第三方授權。請只提交有權公開的自寫內容和來源連結，勿上傳原始資料或內部審查附件。

## 重建及驗證

修改來源後用 Python 3.11 以上執行 python build.py，再執行 python verify.py。若有 R3901 官方 JSON，可用 python verify.py 檔案路徑一併檢查版本。先查來源、授權、署名及內容，審核生成差異。撤回時須移除舊的靜態網頁、純文字、API 與快照，不能只從索引除名。

線上版使用 home.part、style.css、studio.js、browse.js 及 chart.py。GeoTeachAI.html 與 tool.template 為第三輪下載版存檔。重建 geo 的投影座標需 pyshp、Shapely 2.1 以上與 pyproj，執行 python boundaries.py 來源目錄。見 README 的圖資說明。GitHub Pages 由 main 根目錄發佈，不可提交私人資料。

## 第一次參與

- 想回報錯誤或推薦資料，直接[開一則 Issue](https://github.com/hch-stack/GeoTeachAI/issues/new)。不必取得寫入權。
- 想幫忙修正，按 Fork 複製專案，另外建立分支，改完送 Pull Request。請另一位維護者核對原始來源、數字、單位及授權。
- 長期維護者可由擁有者在 Settings → Collaborators → Add people 邀請。個人倉庫協作者有寫入權，建議先以 Pull Request 合作。

## 資料巡檢

[GitHub Actions](https://github.com/hch-stack/GeoTeachAI/actions) 設計為每週一臺灣時間 06:17 排程，實際執行可能延遲。選取「GeoTeachAI 資料與網址檢查」後可按 Run workflow。若長期無活動，GitHub 可能暫停排程。

- data 比對 api/verified.json 內的 WDI 已收錄年份、版本與數值，並檢查巴西人口案例。新增年份及其他機關數值仍須人工查核。
- links 查資料卡來源、WMTS 服務目錄與原站、Natural Earth 原始界線網址。HTTP 成功只表示可以連線，請人工確認是否導向登入頁或內容已變更。
- 任一項目待查會使該工作顯示紅色。從執行頁摘要查看前 25 項，下載 review-data 或 review-links 壓縮檔查看 results.csv，保留 14 天。檢查不會回寫資料。
- 版本變更先查修訂說明。疑似失效請換時間重試，改網址前確認發布機關和資料內容。權限或限流勿直接刪除。複核後以 Pull Request 提交差異。
- 本機也可執行 python monitor.py --scope data 或 python monitor.py --scope links。每次執行會覆寫本機 reports/results.csv，請先保存前一份報告。
