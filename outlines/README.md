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
