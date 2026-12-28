# GeoTeachAI 資料取用與查證

[回到專案首頁](../README.md) · [English overview](../README_EN.md)

## 先確認需要的是來源、數值還是地圖

| 任務 | 入口 | 需要核對 |
|---|---|---|
| 從自然語言找主題 | [閱讀入口](https://hch-stack.github.io/GeoTeachAI/read.html)、[短目錄](https://hch-stack.github.io/GeoTeachAI/read/index.json) | 先查合併表，再查主題和卡號。 |
| 核對來源與定義 | [全站索引](https://hch-stack.github.io/GeoTeachAI/index.json)、[程式指引](https://hch-stack.github.io/GeoTeachAI/api/guide.json) | 資料卡可能只列原站，不能從標題推算數值。 |
| 取完整表格 | [統計表目錄](https://hch-stack.github.io/GeoTeachAI/api/tables.json) | 讀取 packet，核對欄位、筆數、期間、單位、來源與限制。 |
| 自行執行 Python | [製圖資料包](https://hch-stack.github.io/GeoTeachAI/api/ready.json)、[精簡索引](https://hch-stack.github.io/GeoTeachAI/lite/index.json) | 先審閱 [draw.py](../draw.py) 和 [chart.py](../chart.py)，使用同一版本的資料與界線。 |
| 回傳瀏覽器連結 | [四種統計地圖](https://hch-stack.github.io/GeoTeachAI/api/stat-maps.json)、[其他圖表](https://hch-stack.github.io/GeoTeachAI/api/charts.json) | 兩套網址格式不同，請從對應目錄複製完整網址。 |

### 以亞洲高齡人口為例

1. 在統計地圖目錄開啟 [cards → C02 → links](https://hch-stack.github.io/GeoTeachAI/api/stat-maps/C02.json)。
2. 找到年份 2022、區域 asia、單位 %、圖種 shade 的項目，把其中的 [url](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C02-2022-value-shade-asia) 交給教師。
3. 題目若要求別的年份，不能把 2022 年的值套上新年份。若只取得目錄，請說明尚未讀到原始數值。

跨洲國家依 Natural Earth 的整國分類處理。按洲篩選各國不能直接得到全洲人口比例。計算全洲比例需要同時期、同範圍的分子與分母，並說明缺漏地區。

## 專題與限制

- [臺灣農業](https://hch-stack.github.io/GeoTeachAI/api/agriculture.json)需核對作物代碼、期作、面積與收量。[報表差異](https://hch-stack.github.io/GeoTeachAI/api/crop-audit.json)未解決前不可混加。
- [跨年資料](https://hch-stack.github.io/GeoTeachAI/lite/world-series.txt)需核對缺年、統計定義與邊界變動。世界銀行各指標也可能有不同上游提供者。
- [地震與火山分析](https://hch-stack.github.io/GeoTeachAI/spatial/lab.html)請保留事件、期間與距離。引用[預先計算結果](https://hch-stack.github.io/GeoTeachAI/spatial/summary.txt)時，註明採用本站統計。
- [自然地理統計](../spatial/nature.txt) · [獨立觀測案例](../review/independent.md) · [測網資料](../review/waveforms.txt) · [衛星取樣日期](../review/sensors.txt)
- 課綱配對是備課參考。AI 模擬試讀不等同真人教師驗收。原始資料以各發布機關版本及授權為準。

## 維護與測試

在倉庫根目錄執行。建置會重新產生資料頁、地圖目錄和中英文 README 的統計區塊。請一併提交生成檔。

```sh
python3 build.py
python3 -m unittest discover
python3 quality.py
python3 verify.py
python3 check_stat_maps.py
```

[更新規則](../AI-READY.md) · [送審流程](../CONTRIBUTING.md) · [製圖目錄生成器](../stat_catalog.py) · [統計地圖 Python 程式](../stat_plot.py)
