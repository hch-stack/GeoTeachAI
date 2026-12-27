# 共同維護

**教師**可在 [Issues](https://github.com/hch-stack/GeoTeachAI/issues) 提出問題。請提供資料編號、教學用途、原始機關網址、遇到的問題及日期。請勿附上學生作品、可辨識個人的位置、帳密或授權不明的附件。

**編輯者**請在分支內修改對應的 sources 檔案，保留既有編號。每筆只放 id、title、links 三欄。新編號不得重複。使用公開 HTTPS 網址，移除識別個人的參數、金鑰與限時簽章。同步更新 catalog.csv、index.json 的筆數及說明文件。

**送出變更**時請列出機構、更新版本、查閱日、授權依據、舊值或舊連結與改動原因。若有爭議，請並列來源，保留歷史紀錄，等其他維護者複核後再合併。

**授權範圍**　外部資料、圖資和標誌依各權利人的條款使用。本目錄不代第三方授權。請只提交有權公開的自寫內容和來源連結，勿上傳原始資料或內部審查附件。

更新 sources、catalog.csv、index.json 或 tool.template 後以 Python 3 執行 python build.py。檢查 cards、start.txt、GeoTeachAI.html 差異，刪除已撤回的卡並核對快照是否仍可用。巴西官方資料變更時須重新核對各州、聯邦區及定義才能更新 Python 中的摘要值。勿略過版本檢查。快照各自適用原授權，新增前需附授權及署名。

第三輪起請一併檢查 data、directory.html、ai.html、sitemap.xml、index.html、routes.json 及 index.json。districts.json 是教學用 SVG 路徑。重建時用 districts.py 讀入已合併簡化之鄉鎮 GeoJSON（TWD97 經緯度，properties.name 為完整縣市區名），需 pyproj 及 Shapely 2。一般更新只需 python build.py。GitHub Pages 從 main 根目錄發佈，請勿提交任何私人資料。
