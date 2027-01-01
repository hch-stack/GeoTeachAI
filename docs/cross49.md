# 從原表查證到跨機構比對

[抽樣紀錄與各筆差額](../guide/cross49.json)｜[WDI 同源原表核對](../guide/wdi48.json)｜[比對程式](../cross49.py)

2027 年 1 月 1 日取回六份官方資料。抽查四個主題、八項 WDI 指標，涵蓋 14 國，共 213 個指標、國家與年份組合。25 筆數值相等，都有共用來源的可能。182 筆數值不同，5 筆口徑不同僅並列，1 筆 WDI 空白。**沒有一筆能確認兩個獨立來源一致，維持原查證等級。** 不同機構可能共用調查、國家申報或模型輸入。另行估算可供檢視差異，無法據此確認觀測獨立。

## 樣本與結果

歐洲七國為比利時、捷克、德國、西班牙、芬蘭、法國、瑞典。PM2.5 樣本加上美國、巴西、南非、中國、印度、日本、韓國。各列只在同一經濟體和同一年內對照，不外推至其他國家或年份。

| WDI 指標 | 地區與年份 | 比對單位 | 同值 | 不同值 | 其他 |
|---|---|---|---:|---:|---|
| SP.POP.TOTL 年中人口 | 美國 2020–2025 | 人 | 6 | 0 | |
| SP.POP.65UP.TO.ZS 高齡人口占比 | 美國 2020–2025 | % | 0 | 6 | |
| AG.PRD.CREL.MT 穀物產量 | 歐洲七國 2020–2024 | 公噸 | 7 | 28 | |
| AG.LND.CREL.HA 穀物生產用地 | 歐洲七國 2020–2024 | 公頃 | 12 | 23 | |
| EG.ELC.NUCL.ZS 核能發電占比 | 歐洲七國 2020–2024 | % | 0 | 34 | 1 筆 WDI 空白 |
| EG.ELC.NGAS.ZS 天然氣發電占比 | 美國 2020–2024 | % | 0 | 0 | 5 筆口徑不同 |
| EN.GHG.CO2.MT.CE.AR5 二氧化碳排放量 | 歐洲七國 2020–2024 | 百萬公噸 CO₂e | 0 | 35 | |
| EN.ATM.PM25.MC.M3 年均 PM2.5 暴露 | 14 國 2020–2023 | μg/m³ | 0 | 56 | |

## 如何讀取差異

- **人口**　[美國普查局 2025 版](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/national/asrh/nc-est2025-agesex-res.csv)取 SEX=0、各年 7 月 1 日 POPESTIMATE。AGE=999 為全體，65 至 100 歲組加總為高齡人口，末組含 100 歲以上。2023 年總數同為 336,755,052 人。WDI 總人口列有國家統計機關，高齡比率則採聯合國 WPP。美國推計約 18.10%，WDI 約 17.43%，相差約 0.67 個百分點。兩種估計仍可能共用普查資料。
- **農業**　[Eurostat 作物統計](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/apro_cpsh1?format=TSV&compressed=true)取 C0000 穀粒用穀物，包含種子。產量與面積分別從千公噸、千公頃乘 1,000。2023 年法國收穫量為 64,252,500 公噸，較 WDI 多 11,690 公噸。先核對歐盟標準含水率、作物範圍與播種或收穫面積。WDI 採 FAO，兩表可能來自相同國家申報。
- **能源**　[Eurostat 發電統計](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_bal_peh?format=TSV&compressed=true)以核能毛發電量除以全部毛發電量，單位均為 GWh。WDI 採 IEA，可能共用聯合問卷。德國 2024 年 Eurostat 為 0，WDI 空白，保留缺值。[美國能源資訊署表 7.2a](https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.02A)取 YYYYMM 末兩碼 13 的年度合計。天然氣與全體均為淨發電量，與 WDI 口徑未對齊，不算差額。
- **環境**　[歐洲環境署排放清冊](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/env_air_gge?format=TSV&compressed=true)取 CO2、TOTX4_MEMO，排除土地利用、土地利用變遷與林業及備忘項目。CO₂ 的當量係數為 1，千公噸除以 1,000 得百萬公噸。2023 年法國清冊比 WDI 的 EDGAR／IEA 估算少 5.13893 百萬公噸，須核對排放邊界與能源統計來源。[WHO 年均 PM2.5](https://ghoapi.azureedge.net/api/SDGPM25)取國家全年城鄉合計的 NumericValue。與 WDI 的 GBD 2023 暴露估算比較時，模型與人口權重可能不同，測站及衛星資料可能重疊。差額不代表統計顯著性。

## 重現與複查

在倉庫根目錄執行以下指令，只需 Python 標準庫。

```sh
python cross49.py
python -m unittest test_cross49
```

離線模式核對本站 CSV、JSON 與 WDI 查證快照，依各卡 fields 的順序使用 inputs 重算 external。delta 為外部值減 WDI，占比相減以百分點計。採十進位運算，不以容差認定相等。equal 與 different 只描述換算後數值，不能判斷哪份資料有誤。incompatible 與 wdi_blank 均不計差額。

連線重查可執行 `python cross49.py --fetch > /tmp/cross49-candidate.json`，再用 `diff -u guide/cross49.json /tmp/cross49-candidate.json` 覆核來源、資料期、旗標及數值。程式不自動覆寫查證紀錄。各來源的 SHA-256 對應下載檔原始位元組，Eurostat 採壓縮檔摘要。官方更新或重新壓縮都可能改變摘要。倉庫只保留抽樣欄位，離線重算不能取代重新下載。
