const q = document.querySelector('#q')
const topics = [...document.querySelectorAll('article')]
const normalize = text => text.toLowerCase().replaceAll('台','臺').replace(/\s/g,'')
q.addEventListener('input', () => {
  const term = normalize(q.value)
  for (const t of topics) {
    const words = (t.innerText || t.textContent) + ' ' + t.dataset.tags
    t.hidden = !normalize(words).includes(term) &&
      !t.dataset.tags.split(' ').some(x => normalize(x).length > 1 && term.includes(normalize(x)))
  }
  const found = topics.filter(t => !t.hidden).length
  document.querySelector('#notice').textContent = found ? '符合 '+found+' 個主題' : '試試更短的關鍵字，或從首頁搜尋全部資料。'
})
