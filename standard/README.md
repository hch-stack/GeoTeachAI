# 地理教學標準圖庫

臺灣與世界地理並行，先處理國高中共通的讀圖需求。依課綱與用途標示必備、延伸、探究，不以數量設定收錄門檻。分類分為實證地圖、統計圖表、概念示意圖與理論模型。模式格網仍列入實證地圖，與直接觀測的差異列在限制欄。課綱連結只表達可用來討論的內容，不代表完整涵蓋該條。

先讀 [start.txt](start.txt)，再按 [index.json](index.json) 的 unit、codes、category、level 選用。files 提供四種同圖幅 SVG 與 CSV。先核對來源、資料期間、單位與限制，另製圖時保留署名，勿混用測站常年值與格網月估計值。SVG 可在向量繪圖軟體修改，Python 程式須搭配本倉庫的原始快照使用。可調整圖面、地區選取或取樣參數，變更後須重新核對標題、投影與資料說明。教師自行決定如何分析或命題。

## 從倉庫根目錄重建

Python 3.11 以上。地形圖另需 NumPy、ContourPy。例行建站使用已產出的圖件與各目錄 items.json，不必連到第三方服務。

    python standard/climate/build.py
    python standard/terrain/build.py
    python standard/society/build.py
    python standard/ocean/build.py
    python standard/atmos/build.py
    python standard/isotherms/build.py
    python standard/streams/build.py
    python standard/land/build.py
    python standard/models/build.py
    python standard/publish.py
    python -m unittest test_standard_gallery

洋流示意以 NOAA 和 Britannica 的大洋環流說明為依據，曲折位置為教學概化，未描繪每一支流。gyres.csv 是對照表。drifters.csv 則為 NOAA 年平均格點值，東向與北向為正（m/s），逐點保留 ERDDAP 網址，資料截至 2023-02-28，未標示起年，不可解讀為當年流況。圖面以等長向量表示羅盤方向，並非等經緯度投影上的實際位移。舊路徑 outlines/svg/currents.svg 同步採觀測版黑白圖。全球板塊圖的 CSV 僅列地震，板塊界線另見 layers。各圖第三方資料沿用原授權。

## 第二階段

七單元合計 29 組、116 個 SVG。從 start.txt 取得單元目錄，或依 index.json 的 unit_index 尋找來源及版本。舊版圖件的網址與區段錨點保留。全球洋流獨立列為第七單元。每張圖的 csv_content 標明內容，定位點、概念對照表與模型均不能當成原始觀測或區域邊界。

- 全球氣候採 Beck et al. 1991–2020 柯本氣候格網，合併 30 類為五大類。離線重建使用 kg05.txt，原檔核對與擷取方法見 atmos/build.py。三圈環流是理論模型。
- 站點為臺灣本島 16 站的常年值。等溫線另取 CHELSA V2.1 的 1981–2010 年模式資料，不能把兩圖的差直接視為氣候變遷。isotherms/fetch.py 只向原站取得涵蓋臺灣的圖塊，重抓需要 Pillow、NumPy、imagecodecs。以 0.1 K 解碼後減 273.15，格心向東遞增，CSV 保留裁切前格網。圖面依 Natural Earth 本島海岸概化裁切。原站授權 CC0，Karger et al. 2021，https://doi.org/10.16904/envidat.228.v2.1 。
- 洋流資料採 NOAA Global Drifter Program (GDP) 年與月平均格點。原始月份 0、6 轉成 1、7，CSV 東、北分量單位 m/s。取樣間距為中高緯 1°、太平洋低緯 2°、北印度洋 2.5°。缺值略過，低於 0.05 m/s 的向量以圓點呈現。執行 streams/fetch.py 可更新四份來源快照，須先查核版本和截止日期。This study used data collected and made freely available by the NOAA Global Drifter Program (https://www.aoml.noaa.gov/phod/gdp/) accessed from https://erddap.aoml.noaa.gov/gdp/erddap/index.html (CC BY 4.0).
- 人口金字塔以 2025 年底戶籍人口分組，線上重核可加 --verify-moi。世界人口密度為 2023 年國家與地區平均。兩者不宜混用。
