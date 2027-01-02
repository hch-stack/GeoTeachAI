# GeoTeachAI 2.0｜地理資料、空間圖層與 Python 製圖

[正式網站](https://hch-stack.github.io/GeoTeachAI/) · [課綱查詢](https://hch-stack.github.io/GeoTeachAI/curriculum.html) · [現成圖庫](https://hch-stack.github.io/GeoTeachAI/gallery/index.html) · [空白地圖工坊](https://hch-stack.github.io/GeoTeachAI/blank.html) · [技術規範](docs/GeoTeachAI-2.0.md)

GeoTeachAI 為教師、GIS 軟體與外部 AI 提供可追溯的地理資料與圖件。Python 在建置時產生靜態索引，GitHub Pages 以 HTTPS 發布。用戶端可直接讀取 CSV、JSON、GeoJSON、SVG 與純文字。瀏覽器製圖使用 Pyodide 執行 Python。外部 AI 能否讀取網頁與執行程式，仍取決於各平台的工具與額度。

## 2.0 取用路徑

| 需求 | 入口及判讀方式 |
| --- | --- |
| 依指標選圖 | 從 [選圖指引](quick/start.txt) 讀取 [分層目錄](quick/catalog.json)，依主題選 `mini` 與 `menu`。用相同鍵對照 `labels` 和 `routes`。長選單可改讀 `lite`，短卡每頁上限 2 KiB。 |
| 依課綱取圖 | [學段目錄](gallery/lessons.txt) 涵蓋 280 條學習內容。48 條可直接讀圖，125 條僅供輔助，107 條尚缺適用現成圖。讀取 [課綱範例](api/lessons/G-Db-V-3.json) 的 `figure_fit` 可取得配圖與限制。 |
| 地理教學標準圖庫 | [七單元](https://hch-stack.github.io/GeoTeachAI/standard/index.html) · [短目錄](standard/start.txt) · [結構化紀錄](standard/index.json)。按課綱挑選 29 組圖的彩色、黑白、練習與空白 SVG。[重建與資料限制](standard/README.md) |
| 下載現成圖 | [圖庫短目錄](gallery/start.txt) 收錄 781 組。依 [圖件紀錄](gallery/item/nature46-andes.json) 的 `svg`、`bw`、`practice`、`csv` 選取可用版本。缺少欄位時請勿自行拼接檔名。 |
| 自訂底圖 | [底圖清單](outlines/start.txt) 和 [組合參數](outlines/compose.txt) 列出支援範圍。可直接開啟 [全臺鄉鎮界](https://hch-stack.github.io/GeoTeachAI/blank.html?base=tw-town) 或 [玉山周邊等高線](https://hch-stack.github.io/GeoTeachAI/blank.html?base=yushan)。 |
| 核對人口與界線 | [彰化縣範例](https://hch-stack.github.io/GeoTeachAI/explore/2024-彰化縣.html) 提供 [全臺分齡 CSV](library/data/ages/AGE2024.csv) 與 [高齡占比製圖連結](https://hch-stack.github.io/GeoTeachAI/core.html?id=AGE2024&plot=senior_pct&county=彰化縣)。以字串讀取 `code`，保留前導零，篩選縣市後再核對界線版本。 |

維護時編輯 [課綱配圖對照](curriculum_fit.json)，再以 `python build.py` 重建。圖庫的 `course_refs` 包含所有關聯，`direct_refs` 為可直接讀圖的子集。資料定義與查證範圍由本站維護，分析方法與工具由使用者自行選擇，詳見 [地理分析通則](quick/principles.txt)。

[網站](https://hch-stack.github.io/GeoTeachAI/) · [全庫索引](https://hch-stack.github.io/GeoTeachAI/answers/cards.json) · [GIS 圖層](https://hch-stack.github.io/GeoTeachAI/gis/index.json) · [查證紀錄](https://hch-stack.github.io/GeoTeachAI/guide/quality.json) · [協作規範](CONTRIBUTING.md) · [授權](NOTICE.md) · [English](README_EN.md)

[全庫選圖指引](https://hch-stack.github.io/GeoTeachAI/quick/start.txt) · [HTML 圖表速查](shelf/find.html) · [跨主題速查](https://hch-stack.github.io/GeoTeachAI/quick/catalog.html) · [分層 JSON 索引](quick/index.json) · [世界銀行指標中英對照](wdi-zh.tsv) · [自然地理樣線與剖面](nature46/index.json) · [統一館藏與推薦規格](docs/library.md) · [短文字入口](shelf/start.txt) · [直接製圖](shelf/routes.txt) · [替代圖與限制](shelf/alternatives.txt) · [圖表集](stock41/index.html) · [機器索引](shelf/index.json) · [教師館藏](https://hch-stack.github.io/GeoTeachAI/shelf/index.html)

<!-- counts -->
| 原目錄主題 | 全站資料卡 | CSV 統計表 | 課綱學習內容 | 其中附試算表 | 統計地圖設定 |
|---:|---:|---:|---:|---:|---:|
| 11 | 7,717 | 6,571 | 280 | 233 | 8,312 |
<!-- /counts -->

資料卡 ID 是站內資源識別碼。同一份原表可能依年份、區域或指標衍生多張卡。卡片數、獨立來源數與觀測筆數各有不同的統計口徑。

## 1. 資料來源與處理方式

| 資料類別 | 原始提供者與來源 | 站內處理與限制 |
| --- | --- | --- |
| 臺灣人口與遷徙 | 內政部戶政司 [出生死亡月報](https://data.gov.tw/dataset/131138)、[遷徙月報](https://data.gov.tw/dataset/77144)、[村里單一年齡人口](https://data.gov.tw/dataset/77132) | [鄉鎮年表](library/data/annual/README.md)依登記年彙總。流量與年底人口存量分開處理。 |
| 臺灣農業 | 農糧署[農情調查作物統計](https://agr.afa.gov.tw/afa/pgcropcity_cond.jsp) | [原表查詢參數](api/crop-audit.json)保留作物、年度與地區。比較前核對種植面積、收穫面積、收量及單位。 |
| 世界人口、經濟與環境 | 世界銀行 [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) | [世界指標與經濟體資料](library/data/README.md)依指標代碼、經濟體及年份整理。區域彙總另列，避免與成員重複加總。 |
| 測站氣溫與地形 | NOAA NCEI [GHCNm v4](https://www.ncei.noaa.gov/pub/data/ghcn/v4/)、[ETOPO 2022](https://doi.org/10.25921/fd45-gt74) | [測站資料](library/spatial/README.md)記錄基準期及有效年份。[高程剖面](library/spatial/nature/README.md)為沿線格點取樣。 |
| 行政區界線與參考圖層 | 內政部地政司[村里界](https://data.gov.tw/dataset/130549)、[Natural Earth](https://www.naturalearthdata.com/) 等 | [圖層清單](gis/index.json)提供來源、座標、欄位、限制與檔案摘要。臺灣鄉鎮界由村里界合併簡化，不適用於地籍測量。 |

[外部來源目錄](https://hch-stack.github.io/GeoTeachAI/external.html)與[地圖服務目錄](https://hch-stack.github.io/GeoTeachAI/atlas.html)另列 API、WMTS、衛星影像及歷史地圖。僅提供服務網址的資源仍受原站存取條件與授權限制。

## 2. 儲存與發布架構

單一 Git 倉庫同時管理來源紀錄、資料快照、建置程式與發布檔。不同讀取格式共用同一個資料卡 ID。站內 `api/` 提供預先產生的檔案，篩選、空間連結與運算由用戶端執行。

```text
library/data/ + library/spatial/ → core_build.py → core/ ──┐
sources/ + catalog.csv + samples/ ──────────────────────────┤
concepts.json + 查證紀錄 + 圖層與製圖設定 ──────────────────┘
                              ↓
                           build.py
                              ├─ answers/        全庫卡號、純文字與分頁
                              ├─ api/ + tables/  統計表、欄位、來源與製圖設定
                              ├─ guide/          主題關聯、課綱與查證索引
                              ├─ gis/            標準座標圖層與中繼資料
                              └─ official/       原表查證索引及製圖工具
```

### 索引範圍與欄位

| 入口 | 讀取方式 |
| --- | --- |
| [answers/cards.json](answers/cards.json) | **全庫**。以卡號取得 `url`、`rows`、`pages`、`group`。多頁資料須逐頁讀取。`rows: 0` 表示索引未提供資料列，不能當成觀測值零。 |
| [api/cards.json](api/cards.json) | **原目錄**。`access` 為 `csv`、`source` 或 `live`，分別表示固定快照、來源指引或須連線查詢。 |
| [core/index.json](core/index.json) | **核心資料庫**。按 `batches[].url` 讀取分組，或在 [core/search.json](core/search.json) 依 `format` 解析欄位，再讀 `core/{batch}.json`。卡片提供 CSV、JSON、摘要與可用圖表。 |
| [guide/topics.json](guide/topics.json) | 教學詞彙、同義詞、相關主題及課綱代碼。`related` 只供探索，不能據此替換統計指標。 |
| [guide/quality.json](guide/quality.json) | 以 `cards[id]` 查狀態，依 `legend` 解碼，再讀 `evidence[id]` 的查證日期、範圍或版本。 |
| [guide/wdi48.json](guide/wdi48.json) | WDI 原表逐格比對，含原檔雜湊、年份、數值與空白數。查證範圍限本站摘錄。 |
| [全庫製圖選單](quick/catalog.json) · [年度人口範例](quick/draw/TWA2025.json) | 優先走 `mini → menu`。按 `labels`、`types` 和適用範圍選同鍵 `routes`，另見[取用與測試規則](docs/library.md#全庫選圖與短版目錄)。 |
| [世界指標選圖](quick/world.html) · [範例 JSON](quick/draw/WB-SP.POP.TOTL.json) | 每個指標的 `browser.menu` 指向已登錄的 `routes`。依資料尺度、年份或經濟體選取完整網址。[選圖規則](docs/library.md#世界指標製圖) |
| [每月原表巡檢](docs/monitor49.md) · [跨機構比對](docs/cross49.md) · [能源異常](docs/energy49.md) | 巡檢輸出差異與更新候選，實際改值需複核。第二來源保留取樣範圍與上游關係。 |

### 站內資料不足時

[AI 取用指引](START.md)、[Skill](skills/README.md) 與程式入口共用查證原則。[index.json](index.json) 和 [api/guide.json](api/guide.json) 的 `external_source_policy` 提供完整文字。外部 AI 依自身連網能力查找原始資料，網站不會代為搜尋或自動收錄新資料。

先查 GeoTeachAI。站內不足、未收錄或網頁受阻時，除非使用者限定來源，請主動上網搜尋政府、國際組織或研究機構的公開原表。讀不到不代表未收錄。分列站內與外部資料，附發布機構、原始網址、年份、地區、尺度、定義、單位和限制。實際讀到原表並核對數值才能標為已查證，搜尋摘要與同源轉載不算獨立查證。來源衝突請並列差異。若只有相近資料，標為替代方案，說明差異和不能回答的部分，經使用者同意才能採用。查證後先討論方法，等使用者確認再分析及用 Python 製圖。勿套用不符的本站製圖網址。不能連網或查證時明說，提供建議機構與關鍵字，不編造數字或網址。搜尋勿傳送個資或私有檔案。

### 查證狀態

| 代碼 | 證據範圍 |
| --- | --- |
| A | 兩個獨立來源已核對同一組數值。此為預留等級，實際覆蓋以索引為準。 |
| B | 已對照原表，限紀錄所列的版本與欄位。 |
| C | 已檢查檔案及列數，數值待核對。 |
| D | 僅有來源，須回原站取得數值。 |
| E | 須即時查詢，尚未核對。 |

`period` 是觀測期間，`version` 是原表版本，`date` 是查證日。SHA-256 可確認檔案內容是否符合快照。從同一機關的 API 與下載檔重算只能驗證處理流程，不能視為獨立觀測。

## 3. 程式取用

發布根網址為 `https://hch-stack.github.io/GeoTeachAI/`。讀取本站靜態檔案無須 API 金鑰。需要重現分析時，記錄 Git commit、資料卡 ID、原表版本、觀測期間、檔案摘要與界線版本。Pages 網址會隨發布更新。

### 依卡號讀取資料

```sh
base=https://hch-stack.github.io/GeoTeachAI
curl -fsSL "$base/answers/C49.txt"
curl -fsSL "$base/api/tables/C49.json" -o C49.json
```

[C49](api/tables/C49.json) 的 `fields` 定義 `rows` 各欄順序，`source`、`terms`、`limit` 記錄來源、授權及限制。該表從 C08 擷取臺中市 29 區，兩表不可重複加總。比例須以同區高齡人口除以年底戶籍總人口。C49 未附行政區代碼。若要以代碼連結圖層，須先核對同一年度的區名與代碼對照表。

### 用 Python 將鄉鎮年表連結至行政區界線

以下範例僅使用 Python 標準函式庫。從核心索引定位 `TWA2025`，驗證統計表與界線的 SHA-256，再檢查代碼唯一性、年度及雙向涵蓋範圍。

```python
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

BASE = "https://hch-stack.github.io/GeoTeachAI/"

def fetch(url, digest=None):
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"檔案摘要不符：{url}")
    return data

def unique(rows, key):
    result = {}
    for row in rows:
        code = key(row)
        if not isinstance(code, str) or not code or code in result:
            raise ValueError(f"行政區代碼無效或重複：{code!r}")
        result[code] = row
    return result

index = json.loads(fetch(BASE + "core/search.json"))
batch = next(row[1] for row in index if row[0] == "TWA2025")
cards = json.loads(fetch(BASE + f"core/{batch}.json"))
card = next(c for c in cards if c["id"] == "TWA2025")
raw = fetch(card["csv"], card["sha256"]["csv"])
rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
stats = unique(rows, lambda r: r["code"])

layer = json.loads(fetch(BASE + "gis/index.json"))["layers"]["town"]
geo = json.loads(fetch(layer["url"], layer["sha256"]))
areas = unique(geo["features"], lambda f: f["properties"]["code"])
if stats.keys() != areas.keys() or len(stats) != card["count"]:
    raise ValueError("統計表與界線涵蓋範圍不一致")

for code, row in stats.items():
    if row["period"] != "2025":
        raise ValueError(f"年度不符：{code}")
    areas[code]["properties"]["births_2025"] = int(row["births"])

Path("births-2025.geojson").write_text(
    json.dumps(geo, ensure_ascii=False), encoding="utf-8"
)
print(len(areas), sum(int(row["births"]) for row in stats.values()))
```

此版本預期輸出 `368 107812`，分別為配對行政區數與全年出生登記人數合計。輸出圖層可由 QGIS 直接載入。散布衍生圖層時須一併保留統計表及界線的來源與署名。

**座標規則**　[GIS 入口](gis/start.txt)的 GeoJSON 採 OGC:CRS84，座標順序為 `[經度, 緯度]`，不翻轉 Y。行政區代碼以字串保留前導零。量距或計算面積須選用合適的投影或測地方法。舊版 SVG 繪圖檔另有 `[X, -Y]` 編碼，僅對[座標規格](geo/coordinates.json)列出的檔案套用還原規則。

### 空白底圖與等高線

從[短目錄](outlines/start.txt)取得地區 ID，或依[課綱代碼](outlines/courses.json)讀取 `maps`。查詢 [outlines/index.json](outlines/index.json) 的 `cards[id]` 可分別取得可編輯頁面、Python 預繪 SVG、來源與適用限制。有 `geojson` 欄位時可直接抓取原始幾何。標示採行政區代碼，分享連結可重複帶入 `mark`，不需執行 JavaScript 即可另取底圖與圖資。

[臺灣鄉鎮標示範例](https://hch-stack.github.io/GeoTeachAI/blank.html?base=tw-town&mark=63000010:甲&mark=66000010:乙&mark=64000010:丙) · [玉山等高線](outlines/geo/yushan.geojson) · [資料來源與重建流程](outlines/README.md)

[自訂範圍與疊圖](outlines/compose.txt)用 `center` 搭配 `radius`、`bbox` 或 `area` 指定範圍。以 `layers` 選取圖層，等高線另需 `interval`。瀏覽器的 Web Worker 以 Pyodide、Shapely、PyProj 及 ContourPy 處理幾何與高程。來源與版本寫入下載的 GeoJSON，高程圖磚按需下載。參見[限制與複核流程](outlines/README.md)。

### AI Agent 與製圖

1. 從[統一入口](https://hch-stack.github.io/GeoTeachAI/)或[精簡文字目錄](answers/index.txt)定位卡號。若讀取遭截斷，改用[分層目錄](https://hch-stack.github.io/GeoTeachAI/read.html)，核對預期筆數與頁數。
2. 確認指標、年份、空間尺度、單位、分母及缺值。透過 [api/stat-maps.json](api/stat-maps.json) 的 `cards[id].links` 讀取該卡設定，依條件選取既有 `url`。沒有相符設定時回報缺口。
3. 無法執行 Python 的用戶端可直接回傳[瀏覽器製圖連結](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C49-2025-rate-shade-%E8%87%BA%E4%B8%AD%E5%B8%82)。瀏覽器透過 Pyodide 運算，首次載入依賴外部 CDN。提供連結不代表已完成運算或查證。

本機批次處理可使用 [official/finder.json](official/finder.json) 所列的指標與年份。在倉庫根目錄執行下列兩種模式之一。

```sh
# 連線取得官方原表、核對並製圖
python3 official/flow.zip '2023年全球總人口' --compare '2018年全球總人口'

# 使用固定快照，僅核對封裝內容
python3 official/offline.zip '2023年全球總人口' --compare '2018年全球總人口'
```

檢查輸出目錄的 `report.json`、`values.csv`、`map.svg` 與 `print.svg`。離線模式固定回報 `verified=false`。連線比對失敗時保留錯誤，不得以離線結果宣稱已查證。[工具規格](official/flow.md) · [AI 取用規範](AI-READY.md) · [Skill 安裝](skills/README.md)

## 4. 資料維護與發布

建置與測試需要 Git、Python 3.11 以上及 Node.js。以下指令由倉庫根目錄執行。請先更新來源檔，避免直接修改生成檔後於下次建置被覆寫。

| 異動範圍 | 應修改的來源與重建步驟 |
| --- | --- |
| 原目錄卡片 | 依 [index.json](index.json) 的 `topics[].file` 更新 `sources/`，同步 [catalog.csv](catalog.csv) 的卡號、標題與首個來源網址。快照放在 `samples/`，保留每列來源及授權欄位。 |
| 核心統計與空間資料 | 依 [library/data](library/data/README.md) 或 [library/spatial](library/spatial/README.md) 各子目錄的規格重建資料，再執行 `python3 core_build.py`。 |
| 詞彙與地名 | 更新 [concepts.json](concepts.json) 或 [place-names.json](place-names.json)。同義詞與相關概念分開維護，測站以站號核對。 |
| 原表比對 | 更新 [臺灣查證紀錄](guide/checks.json)或[世界銀行查證紀錄](guide/wdi-check.json)前，覆核原始回應、比對範圍與檔案摘要。重新建置不會自動核准新數值。 |

修改後重建發布檔並執行檢查。若更動官方製圖工具、索引、底圖或封裝資料，須在 `build.py` 之後另執行 `python3 flow_pack.py` 同步離線包。

```sh
python3 build.py
python3 -m unittest discover
node workshop/test-links.cjs
node workshop/test-check8.cjs
python3 quality.py
python3 verify.py
git status --short
```

[資料送審工作流程](.github/workflows/quality.yml)會重新建置並檢查 Git 差異。提交 Pull Request 時須包含來源及對應生成檔，附原始網址、授權、異動原因、數值差異與複測結果，由另一位維護者覆核。保留既有卡號及公開網址。單一倉庫的追蹤檔案上限為 **900 MB**，以 `python3 audit_storage.py` 盤點已提交版本。

### 首頁與靜態圖表索引

首頁保留舊的查詢參數與純文字入口。[圖表速查](shelf/find.html) 由 `shelf_catalog.py` 呼叫 `find43.py`，沿用現有卡片、空白圖與圖表登錄檔。無 JavaScript 的讀取端可沿 HTML 連結到數值頁、來源及完整製圖設定。例如選擇年度後開啟縣市表，直接使用同表的 `county` 連結。保留查詢字串，不能將製圖連結視為已執行 Python 的證明。

[完整製圖索引](match.html)、[快速選圖](plot-links.html)、[圖層與尺度](map-finder.html)及[觀測值](observations.html)按需開啟。維護時執行 `python3 build.py` 後跑完整測試，請勿直接編輯輸出頁。

### 原站巡檢

[GitHub Actions](.github/workflows/monitor.yml) 排定每週一臺灣時間 06:17 執行，也可手動觸發。網路巡檢與離線建置分開執行。各項檢查只產生報告，不自動覆寫資料。

```sh
python3 monitor.py --scope data   --output-dir reports/data
python3 monitor.py --scope taiwan --output-dir reports/taiwan
python3 monitor.py --scope links  --output-dir reports/links
```

- `data` 核對世界銀行既有觀測值、版本與巴西人口案例。
- `taiwan` 核對戶政人口密度、香蕉縣市統計與臺北市雨量的指定期間，另輸出 `taiwan.json`。
- `links` 檢查來源及圖資服務的連線狀態。HTTP 成功不代表內容正確，連線失敗也不能據此判定數值改變。

農糧署 FARM601C 查詢頁若發生網路中斷，改試同年同作物的官方下載版。僅限推送時，若兩次均為網路故障，可覆核七日內的直連紀錄、原表雜湊及本站 CSV 與 API 的 42 個數值。此時工作摘要明列未取得當次原表，舊紀錄不展延。定期、手動與本機巡檢都須取得當次原表。HTTP 錯誤、憑證錯誤、過期、結構或數值差異均不能沿用舊紀錄。

巡檢發現差異時，先檢視 `results.csv`，區分連線失敗、版本修訂、缺值與數值變動，再決定是否更新快照。[維護流程](CONTRIBUTING.md) · [GitHub Issues](https://github.com/hch-stack/GeoTeachAI/issues) · [資料回報](https://forms.gle/mjpzQpvxg2ZSvfqYA)

## 5. 授權

原創程式碼採 [MIT](LICENSE)。HgeoH 自寫的教學文字及詞彙整理採 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hant)。第三方資料、圖資、課綱與軟體各依原授權，Logo 保留權利。詳見[授權與署名](NOTICE.md)。
