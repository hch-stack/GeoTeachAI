# 共同維護

[2.0 架構與永久性設計規範](docs/GeoTeachAI-2.0.md) · [地理知識與分析建議](quick/principles.txt)　獨立整合副本，尚未部署。

介面改版請遵守[教師介面永久性設計規範](docs/teacher-design.md)，並分別驗收教師操作及外部 AI 讀取。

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

## GeoTeachAI 多人協作與資料審查制度

### 教師怎麼參與

[推薦資料](https://hch-stack.github.io/GeoTeachAI/participate.html?type=suggest) 或 [回報更正](https://forms.gle/mjpzQpvxg2ZSvfqYA) 都不用 GitHub 帳號。也可以從資料卡按「這張資料有問題？」帶入卡號。網站只整理文字，請自行貼入 Google 表單並送出。推薦時請保留「推薦」字樣。表單由管理者收件，GitHub 不會自動取得回覆。

### 收件、複核與發布

1. 表單管理者先檢查是否重複。只將去除姓名、聯絡方式和敏感位置的問題摘要交給維護者。不公開表單回覆或附件。涉及個資或侵權，先停止散布相關內容並通知管理者。
2. 維護者填寫[標準審查表](.github/pull_request_template.md)，註明原始資料與授權依據。來源無法核對就退回待查，未確認再散布權時只列合法來源連結。若需重新計算，記錄原值和算法。
3. 從分支送出修改。GitHub 以唯讀權限執行 GeoTeachAI quality，檢查公開網址格式、CSV 欄位、重複列、署名、數值格式、容量及網站重建結果，並測試製圖。首次參與的外部貢獻者可能需要維護者核准執行。不要把密碼或 API 金鑰交給測試。
4. 由非作者的維護者核對原始機關、年份、分子分母、圖例、下載資料與 AI 引用，記錄可重現的查核結果。版本或口徑不同時保留差異，不以平均數取代。核准、要求修正或退回待查，三者擇一。自動通過不代表知識正確。
5. 通過檢查與至少一位獨立審查者核准才合併。發布後重開資料卡和下載連結驗證，再結案。發現錯誤時以 Revert 提交回復並重新驗證。

### 管理者設定

[檢查主分支規則](https://github.com/hch-stack/GeoTeachAI/settings/rules)。倉庫內的 [main-review.json](.github/main-review.json) 只是規則範本。若尚未啟用，至 Settings → Rules → Rulesets → New ruleset → Import a ruleset，匯入 JSON 並確認 Active，指定 main、至少 1 人核准、更新後重審、所有討論已解決、GeoTeachAI quality 通過，以及禁止強制推送和刪除。啟用前請安排另一位有寫入權的維護者，作者不能核准自己的修改。若教師從自己的 Fork 送件，倉庫擁有者可負責核准。

## 維護課綱

編輯 curriculum.json 的 ids，先核對國教院官方 PDF、課綱代碼、頁碼與學習內容，再確認卡號已公開並列出仍需查證的 gap。不可把本站配對標示為官方推薦。原始檔改版須重核指紋與頁碼偏移。執行 python build.py 及 python quality.py，送交第二人複核。

## 永久性製圖規範

每一種新增或修改的地圖與統計圖都必須提供彩色版及黑白印刷版，並在瀏覽器提供學生練習版。未通過以下檢查不得發布。

1. 兩版共用相同的資料、年份、行政區界線、單位、級距與來源。黑白版用明暗、紋理、線型或形狀區別，缺值不能畫成零。指令列製圖也須同時輸出兩版。
2. 瀏覽器製圖完成時呼叫 `attachPrint`。以 SVG 的 `data-part` 標記圖名 `title`、地名或類別 `place`、數值 `value`、圖例文字與圖例符號 `legend`。混合標示請拆為獨立元素。圖例級距屬於圖例。保留來源、授權和必要的判讀限制。
3. 學生練習版須能分別切換四項標示、選擇彩色或黑白、下載 SVG 並列印。從匯出檔移除隱藏項目與滑鼠提示。檔名不得帶題目或答案。不能修改教師原圖。
4. 新增製圖入口時同步更新 test_print_svg.py。用電腦、手機寬度測試，檢查預覽、下載與 A4 列印，逐項核對勾選結果、圖例與圖面。黑白轉換或標示辨識失敗時不得回傳完整原圖充當練習版。

## 教學詞彙與查證紀錄

- 教師可以直接[回報用語](https://forms.gle/mjpzQpvxg2ZSvfqYA)，寫下搜尋詞、期待查到的內容和目前結果。也可參加[教師試用](docs/teacher-trial.md)。
- 維護者在 [concepts.json](concepts.json) 編輯詞彙。aliases 只放可互換的說法，related 放相關概念。註明不適用範圍、可採用的方法，必要時只附原站入口。測站中文名稱以站號核對，保留原名。請依 [授權說明](NOTICE.md) 提交有權授權的內容。
- 修改巡檢程式時先跑 data、taiwan，排程和手動執行會再跑 links。數值來源逾時可再試一次，限流及資料差異須留下待查紀錄。
- 每週一臺灣時間 06:17 的 taiwan 工作核對 114 年底人口密度表、114 年香蕉縣市資料及臺北市 2018–2025 年雨量。執行 `python monitor.py --scope taiwan` 或下載 review-taiwan 的 taiwan.json。失敗時分辨原站無法連線、欄位變更或值不同，禁止自動改寫原值。
- 查證按檔案版本認定。原表比對須留存來源、比對範圍、日期、缺值及檔案摘要於 guide/checks.json。世界銀行版本綁定 guide/wdi-snapshots.json，成功執行 data 後由維護者核對檢查筆數、版本及紀錄網址，更新 guide/wdi-check.json。禁止僅因重建就更新。原表有異動須另人複核，核對後才可更新。獨立查證另須證明觀測獨立、口徑一致。
- 修改後執行 `python build.py` 及 `python -m unittest discover`。同一份資料生成教師及 AI 閱讀格式，不得為了縮小容量刪除既有分享網址。以 `python audit_storage.py` 檢查已提交版本，單一倉庫 900 MB 為上限，500 MB 為分階段最佳化目標。
