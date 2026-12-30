// Human navigation only. Static tables, source links and machine indexes stay in HTML.
const root = new URL('./', import.meta.url)
const path = location.pathname.slice(root.pathname.length)
const tips = {
  'directory.html':'輸入地名或主題，例如「人口老化」。想直接製圖，請篩選「可以畫圖」。',
  'curriculum.html':'先選學段，再找單元。勾選「只看有試算表的條目」，就能找到可練習的資料。',
  'charts.html':'先挑一份有數值的資料，再依教學目的選圖。比較地區比例可用分層設色圖。',
  'stats.html':'先選資料和範圍，再確認指標與單位。核對圖例、年份與缺值後，按「學生練習版」選擇要顯示的標示，或按「列印預覽」印完整黑白版。',
  'compare.html':'選擇同一指標的兩個年份。比較前先確認行政區界線與統計方式是否一致。',
  'agriculture.html':'從作物找產地，先分清楚要比較種植面積、收穫面積或產量。',
  'crops.html':'先找作物和年份，再確認地區與單位。產量高不一定代表每公頃收成多。',
  'atlas.html':'先選地區和年代，再開啟對應的地圖。比較新舊地圖時請留意界線變動。',
  'external.html':'依主題前往原始來源，記下資料年份、單位和使用限制，再交給 AI。',
  'resources.html':'展開感興趣的項目，查閱原始服務。地圖影像適合判讀，計算時請找原始數值。',
  'participate.html':'請附上資料卡網址、發現的問題和可供核對的來源，避免填入學生個資。',
  'spatial/index.html':'先挑一個想比較的地理現象，看看有哪些圖層可用，再把問題交給 AI。',
  'spatial/explore.html':'先指定研究地區，再選想比較的圖層。請留意每個圖層的涵蓋範圍。',
  'spatial/compare.html':'選兩個地區，用相同範圍與條件比較，並檢查有效資料筆數。',
  'spatial/groups36.html':'先看樣點如何分組，再比較坡度。結果只代表這批樣點。',
  'spatial/nature.html':'先找地區，再比較圖層。兩種現象出現在同一地點，仍需更多證據才能解釋原因。',
  'spatial/lab.html':'調整距離再比較事件數，觀察「靠近」的定義如何影響結果。'
}
const css = document.createElement('link')
css.rel='stylesheet'
css.href=new URL('teacher-guide.css',root)
document.head.append(css)
for(const heading of document.querySelectorAll('h1')){
  let tip = tips[path]
  if(path.startsWith('topics/')) tip='挑一張資料卡，確認地區與年份。有「可下載 · 可畫圖」標示的資料可直接試算。'
  if(path.startsWith('data/')) tip=document.querySelector('.card-start')
    ? '先核對年份、範圍與單位，再按「用這份資料提問與製圖」。'
    : '先開啟原始來源，確認有符合需求的數值與年份，再交給 AI。'
  if(path==='core.html') tip=heading.closest('#entry')?'核對欄位與單位後，複製資料給 AI，或下載表格自行分析。':'先找主題，再打開表格確認年代和地區。'
  if(heading.closest('#studio')) tip='確認資料和圖表設定，再用瀏覽器執行 Python。第一次載入可能需要一點時間。'
  if(!tip) continue
  const box=document.createElement('aside')
  box.className='gt-next'
  box.setAttribute('aria-label','快速使用')
  box.innerHTML='<span></span><a href="'+new URL('handoff.html#manual',root)+'">你來找資料</a><a href="'+new URL('handoff.html#agent',root)+'">讓 AI 找資料 ↗</a>'
  box.firstChild.textContent=tip
  heading.after(box)
}
