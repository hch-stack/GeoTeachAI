// Human navigation only. Static tables, source links and machine indexes stay in HTML.
const root = new URL('./', import.meta.url)
const path = location.pathname.slice(root.pathname.length)
const tips = {
  'directory.html':'輸入地名或主題，例如「人口老化」。想直接製圖，請篩選「可以畫圖」。',
  'compare.html':'選擇同一指標的兩個年份。比較前先確認行政區界線與統計方式是否一致。',
  'agriculture.html':'從作物找產地，先分清楚要比較種植面積、收穫面積或產量。',
  'crops.html':'先找作物和年份，再確認地區與單位。產量高不一定代表每公頃收成多。',
  'atlas.html':'先選地區和年代，再開啟對應的地圖。比較新舊地圖時請留意界線變動。',
  'external.html':'依主題前往原始來源，記下資料年份、單位和使用限制，再交給 AI。',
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
  if(heading.closest('#studio')) tip=new URLSearchParams(location.search).has('custom')
    ? '選擇資料與欄位後，再按「用 Python 製圖」。'
    : '地圖或圖表會自動繪製。第一次載入需要一點時間，完成後可下載。'
  if(!tip) continue
  const box=document.createElement('aside')
  box.className='gt-next'
  box.textContent=tip
  heading.after(box)
}
if(document.querySelector('link[href$="style.css"]')) import('./teacher-layout.js')

// Spatial tools retain their individual controls and the original static links.
if(path.startsWith('spatial/') && !document.querySelector('header,nav')){
  const nav=document.createElement('nav')
  nav.className='gt-spatial'
  nav.setAttribute('aria-label','地理工具')
  for(const [url,name] of [['./','GeoTeachAI'],['investigate.html','地理探究'],['gis/index.html','下載圖層'],['charts.html','製圖']]){
    const a=document.createElement('a')
    a.href=new URL(url,root)
    a.textContent=name
    nav.append(a)
  }
  document.body.prepend(nav)
}
