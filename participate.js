const field = key => document.getElementById(key)
const query = new URLSearchParams(location.search)
const purpose = field('purpose')
const source = field('source')
const subject = field('subject')
const reason = field('reason')
const send = field('send')
function updateLabels() {
  const suggest = purpose.value === 'suggest'
  field('subjectLabel').textContent = suggest ? '資料名稱' : '資料卡編號或名稱'
  field('sourceLabel').textContent = suggest ? '原始資料的公開網址' : '可供核對的原始網址（選填）'
  field('explainLabel').textContent = suggest ? '這份資料可以教什麼？' : '哪裡有問題？'
  subject.placeholder = suggest ? '例如各縣市的農業用水量' : '例如 C08 或臺灣高齡人口'
  reason.placeholder = suggest ? '例如讓學生比較不同縣市的用水情形' : '例如地圖標的是 2025 年，但表格寫 2024 年'
  source.required = suggest
  send.hidden = true
}
if (query.get('type') === 'suggest') purpose.value = 'suggest'
else if (/^[A-Za-z0-9_-]{1,40}$/.test(query.get('id') || '')) subject.value = query.get('id')
if (purpose.value==='suggest' && query.get('code')) reason.value='對應課綱 '+query.get('code').slice(0,30)+'　'
updateLabels()
purpose.onchange = updateLabels
field('contribute').oninput = e => {
  send.hidden = true
  e.target.setCustomValidity('')
}
field('contribute').onsubmit = e => {
  e.preventDefault()
  for (const item of [subject,reason]) {
    if (!item.value.trim()) {
      item.setCustomValidity('請填寫內容')
      item.reportValidity()
      return
    }
  }
  if (source.value) {
    const url = new URL(source.value)
    if (url.username || url.password || [...url.searchParams.keys()].some(k=>/^(api[_-]?key|key|token|access_token|signature|sig|password)$/i.test(k))) {
      source.setCustomValidity('請改用不含帳密或金鑰的公開網址')
      source.reportValidity()
      return
    }
  }
  field('draft').textContent = ['【'+purpose.selectedOptions[0].textContent+'】',subject.value.trim(),source.value,reason.value.trim()].filter(Boolean).join('\n')
  field('copyDraft').textContent = '複製內容'
  send.hidden = false
  send.scrollIntoView({block:'center'})
}
