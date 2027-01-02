# 地理教學標準圖庫

臺灣與世界地理並行，先處理國高中共通的讀圖需求。依課綱與用途標示必備、延伸、探究，不以數量設定收錄門檻。分類分為實證地圖、統計圖表、概念示意圖與理論模型。本批沒有理論模型。課綱連結只表達可用來討論的內容，不代表完整涵蓋該條。

先讀 [start.txt](start.txt)，再按 [index.json](index.json) 的 unit、codes、category、level 選用。files 提供四種同圖幅 SVG 與 CSV。先核對來源、資料期間、單位與限制，另製圖時保留署名，勿混用測站常年值與格網月估計值。SVG 可在向量繪圖軟體修改，Python 程式須搭配本倉庫的原始快照使用。可調整圖面、地區選取或取樣參數，變更後須重新核對標題、投影與資料說明。教師自行決定如何分析或命題。

## 從倉庫根目錄重建

Python 3.11 以上。地形圖另需 NumPy、ContourPy。例行建站使用已產出的圖件與各目錄 items.json，不必連到第三方服務。

    python standard/climate/build.py
    python standard/terrain/build.py
    python standard/society/build.py
    python standard/ocean/build.py
    python standard/publish.py
    python -m unittest test_standard_gallery

洋流示意以 NOAA 和 Britannica 的大洋環流說明為依據，曲折位置為教學概化，未描繪每一支流。gyres.csv 是對照表。drifters.csv 則為 NOAA 年平均格點值，東向與北向為正（m/s），逐點保留 ERDDAP 網址，未標示平均起訖年，不可解讀為當年流況。圖面以等長向量表示羅盤方向，並非等經緯度投影上的實際位移。舊路徑 outlines/svg/currents.svg 同步採觀測版黑白圖。全球板塊圖的 CSV 僅列地震，板塊界線另見 layers。各圖第三方資料沿用原授權。
