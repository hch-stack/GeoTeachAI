GeoTeachAI｜自然地理空間分析包
地形、河川、氣候、土壤、土地覆蓋先讀 https://hch-stack.github.io/GeoTeachAI/spatial/nature.txt ，依地名選擇，再引用該月或該深度對應的完整網址。
地震或重大噴發與板塊邊界請先讀 https://hch-stack.github.io/GeoTeachAI/spatial/summary.txt 。引用預先統計並給該列的 lab.html 完整網址，無法執行時不可聲稱自己算過。結果是事件比例，不是災害機率。
地質原圖出處見 credits.txt。CC BY 4.0 授權條文 https://creativecommons.org/licenses/by/4.0/ 。
教師先說明想研究的地區、時間、比較項目，再把這份資料包交給能使用 Python 的 AI。
例如「請用資料包找出 2024 年規模至少 6 的地震，有幾起距模型板塊邊界不到 100 公里？請畫圖並說明限制。」

新地點查土壤、岩性、地質年代與土地覆蓋請用 world.py，詳見文末。地震與板塊量距須實算，不得引用他人比例代替。
AI 先讀 layers.json 查來源與期間。取 analyze.py、map_layers.py 和所選的 geojson 或 json 放在同一目錄。Python 3.9 以上，無需安裝套件。只讀本機檔案，檢查 SHA-256。必須先核對快照版本，不能假設不同時間可做因果分析。
點層選一個：quakes 震央、climate 氣候、profiles 剖面、ocean 海流。
再加任意組合：plates 板塊、rivers 河段及湖心線、coasts 海岸線（輸出最近球面線段距離公里），basins 臺灣流域或 lakes 湖泊（點落在哪些面），tw 臺灣、bd 孟加拉周邊、aus 澳洲、south 南美高程（最近格心，公尺）。
距離使用地球半徑 6371.0088 公里，忽略深度。統計按未四捨五入距離。河道與湖泊為小比例尺概化圖，不作地方精測。流域名稱 review 為 true 時須查原名。空陣列僅代表沒有命中資料內圖形，null 不能補零。
python analyze.py quakes plates --year 2024 > matched.json
python map_layers.py coasts plates quakes --year 2024 --output earthquakes.svg
上述指令使用壓縮檔內的 print_svg.py，同時輸出 earthquakes.svg 和 earthquakes-黑白.svg。若自行下載單一檔案，請將網站根目錄的 print_svg.py 放在 map_layers.py 旁。
python analyze.py climate tw basins --card CL36 > taiwan.json
python map_layers.py tw basins climate --bbox 119.8 21.8 122.1 25.5 > taiwan.svg
python analyze.py climate bd rivers --bbox 87 21 92 27 > dhaka.json
python analyze.py ocean coasts plates --card ZO01 > current.json
python map_layers.py bd rivers climate --bbox 87 21.1 91.9 26.9 > dhaka.svg
bbox 依西、南、東、北，以度表示。分析允許西大於東跨換日線，製圖要分兩張。格網地圖一次僅一張底圖。圖中不同點位可能重疊，計數以資料表為準。圖例為位置標示，不以圓大小代表數值。請附來源、限制及未配對筆數。輸出 SVG 須隨附 layers.json。若無法執行，請明說尚未計算。

新增分析方法與全球高程
請先讀 methods.json，依教師問題選一到三種有依據的方法，說明推薦理由、需要哪些圖層、缺哪些資料，再讓教師選擇、比較或自訂。未提供範圍或年期且會改變結論時才追問。可用 Python 的 AI 也能先執行下列本機規則，這是關鍵字初篩，不代替地理判讀。
python recommend.py "為什麼臺灣西部農業發達？" --custom "只比較兩個縣市"
python elevation.py --bbox 6 45 11 47 --out alps.json
python map_layers.py ice --grid alps.json --bbox 6 45 11 47 > ice.svg
python elevation.py --bbox 179.7 0 -179.7 0.3 --plan
python elevation.py --point 121.55 25.17 --out site.json
下載高程需要連線 NOAA，無金鑰。全球 ETOPO 2022 原始服務間距為 1 角分。單次 12 萬格上限，範圍過大會自動抽稀；指定 --step 角分時超限停止。預覽用 --plan，跨日期線自動分兩片，製圖請分兩幅。無法下載時不可偽造數值。原本的內建格網可離線使用。按需資料另附下載檔中的來源與間距。

新點層可用 soil、geology、volcano；新面層 ice，局部類別格網 cover。volcano 可選 1900–2024 年，僅為重大事件子集，事件數和火山座數不同。geology 的 overlapping_periods 是年代區間重疊的紀，並非精確定年。冰覆區包含冰蓋，不能當作獨立冰川清冊。內建樣點不代表全球連續覆蓋，各主題另見 layers.json。土壤與岩性若引用，請帶原始來源及尺度。
python analyze.py soil cover > soil.json
python analyze.py geology ice > geology.json
python analyze.py volcano plates > eruptions.json
python map_layers.py coasts volcano plates > volcano.svg
python map_layers.py cover --card TC --bbox 120.67 24.145 120.68 24.155 > taichung.svg
cover.json 的 card 選 TC 或 ZS 樣區，範圍須配合各圖磚。點恰落格線時取東側、北側。超出樣區或無有效資料不能斷言該地沒有此種地表。

自選全球陸地位置（需連網）
請下載同目錄的 bundle.zip 解壓縮。先核對位置，使用公開座標，經度在前。只想查部分資料可加 --layers soil geology 或 --layers cover。輸出資料夾必須是新的。
python world.py 120.733 23.93 --out example
python example/analyze.py geology cover
python example/analyze.py soil cover
讀取 example/result.json 和 layers.json，附上原圖引用、缺漏與限制。若取到土地覆蓋會產生 map.svg 與 map-黑白.svg。地圖顯示地表分類，岩性與年代請查 result.json，不能把小比例尺地質資料畫成精細地界。
土壤為 ISRIC 模型三個深度，查詢間隔至少 13 秒。Macrostrat 每點保留所有圖件及出處，地質年代以原單元為準。ESA WorldCover 2021 只讀取 120×120 格，需免費 GDAL 的 gdal_translate，約 10 公尺格網不等於實際地界。缺圖磚、海域或服務中斷不補值。若有失敗，程式回傳代碼 2，查看 errors，已取得的項目仍可用。勿於無網路或缺少工具時宣稱已取用。
