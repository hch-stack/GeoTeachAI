# 空白底圖與地形圖

[精簡取圖指引](start.txt) · [底圖目錄](index.json) · [課綱配對](courses.json) · [教師操作頁](../blank.html)

由 Python 預繪 SVG。瀏覽器只載入選定的圖，處理圖層顯示、區內代表點與分享網址。每張 SVG 可獨立使用。若需另做空間分析，請讀目錄中的 GeoJSON，座標順序為經度、緯度。anchors.json 存放的是 **SVG 的位置**，不可當地理座標使用。

| 範圍 | 資料來源與限制 |
| --- | --- |
| 國家與地區 | [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) 1:50m v5.1.1，公眾領域。[世界界線](../gis/world.geojson) 依原圖資單元拆分，包含屬地等，筆數不代表主權國家數。跨日界線的圖面調整部分島嶼的顯示經度。 |
| 臺灣 | 內政部地政司 2025-10-31 村里界合併簡化，[政府資料開放授權條款第 1 版](https://data.gov.tw/license)。保留[縣市](../gis/county.geojson)與[鄉鎮市區](../gis/town.geojson)原檔。底圖以東經 117.9° 至 122.3°、北緯 21.7° 至 26.6°裁切。 |
| 區域及自然圖層 | 沿用 [workshop](../workshop/) 圖資與出處，臺灣本島使用 TWD97 TM2 121 分帶，格線經投影轉換。單國、行政區與玉山 SVG 採中緯度修正的等距圓柱投影，勿直接量測面積或距離。 |
| 玉山 | [GeoNames 定位點](https://www.geonames.org/1665181/)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。[Mapzen Skadi 來源與署名](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)，SRTM data courtesy of the U.S. Geological Survey。高程格網內插等高線，以定位點為中心在 WGS84 方位等距投影裁切半徑 10 公里並以 12 公尺容差簡化。格距約 30 公尺，不可用於測量、峰高認定或登山導航。 |

## 重建

在倉庫根目錄執行。一般網站建置沿用已提交的圖資。更新圖資時使用獨立 Python 環境，將原始高程檔留在倉庫外。若只重建底圖，可跳過下載和玉山運算。

```sh
python -m pip install 'shapely>=2' pyproj contourpy numpy
tiles=$(mktemp -d)
for id in N23E120 N23E121
do
  curl -fL "https://s3.amazonaws.com/elevation-tiles-prod/skadi/N23/$id.hgt.gz" -o "$tiles/$id.hgt.gz"
done
python -m workshop.yushan "$tiles"
python -m workshop.atlas_build
python build.py
python -m unittest test_outline_atlas
```

玉山建置會比對兩個壓縮檔的 SHA-256、接縫與研究區缺值。來源異動請先複核。課綱配對以既有空白底圖對照和 [手動選圖](../workshop/atlas_courses.py) 為準，僅表示可用的空間背景。新增或異動時同步檢查課綱內容、範圍、尺度及引文。

## 自訂範圍與疊圖

[AI 取圖規則與範例](compose.txt) · [中心點及出處](centers.json)

`workshop/compose.js` 將限定句型轉成經過檢查的參數，或直接讀取外部 AI 提供的參數。預繪圖不需執行 Python。自訂圖使用瀏覽器 Web Worker，從 jsDelivr 載入 Pyodide 0.27.7 與必要套件。執行固定的 [Python 程式](../workshop/compose.py)，不接受網址提供的程式碼。關閉網頁即結束運算。圖資保留在使用者裝置，圖磚提供者可從請求推知研究範圍，分享網址也會包含範圍與標示，請避免輸入個資。

- 圓形由 WGS84 測地正解每 0.5° 取一點建立 720 邊形。行政區由既有 WGS84 面合併，保留離島。國界含原圖資海岸輪廓，顯示範圍過大時可改用經緯度方框。
- 依實際範圍和圖層讀取 GeoJSON，檢查 GIS 來源索引列出的 SHA-256，使用 Shapely 裁切。臺灣河川同時讀取主要及補充河段，合併完全相同的線段。原始圖徵裁切後可能分段，不能用段數計算河川數量。
- 選取等高線時才下載 Mapzen Terrain Tiles 的 Terrarium 圖磚，從最高第 12 層向下選擇不超過 20 幅的層級，以像素中心換算經緯度，由 ContourPy 線性內插。僅保留正高程，等高距不得解讀為垂直精度。格網過粗、圖磚遺失、無效像素或線條過密時停止。若部分圖層無相交圖徵，明列缺漏。若全無有效圖層，不會輸出空圖。
- GeoJSON 的 `metadata` 包含參數、來源、圖磚網址與雜湊、未命中圖層。第一筆為範圍面，其他圖徵的 `properties.layer` 為所屬圖層，等高線以 `elev_m` 表示公尺。輸出 SVG 使用圖面座標，不能取代 GeoJSON。空間重疊本身不足以支持因果推論。
- 使用 `python -m unittest test_compose` 複核短句解析、網址、來源索引及圖資雜湊。使用 `python -m workshop.verify_compose` 額外檢查半徑及裁切，需要 Shapely 2、PyProj。中心點清單由 `python build.py` 生成。
