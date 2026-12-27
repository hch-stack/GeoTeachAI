(() => {
  const el = id => document.getElementById(id)
  const form = el('prepare'), question = el('question'), feedback = el('feedback')
  let revision = 0
  let fileURL
  el('helpBundle').onclick = () => { el('bundle').open = true }
  function update() {
    revision++
    feedback.textContent = ''
    el('shortAsk').nextElementSibling.textContent = '複製網址和問題'
    question.setCustomValidity('')
    const topic = question.value.trim() || '請先問我想教什麼。'
    const stage = form.elements.stage.value
    el("personal").download = "GeoTeachAI-" + (stage === "不指定" ? "" : stage + "-") + "提問.txt"
    const base = 'https://hch-stack.github.io/GeoTeachAI/'
    el('shortAsk').textContent = '請閱讀 GeoTeachAI 首頁與 AI 使用說明 ' + base + '\n教學對象　' + stage + '\n' + topic
    el('request').value = `請以繁體中文協助地理教學，簡單說明，只有影響答案時才追問。
教學對象　${stage}
教學問題　${topic}
分析偏好　${el('approach').value}，也讓我提出其他方法。
希望成果　${el('goal').value}

請從 GeoTeachAI 取用資料
${base}index.json
使用指引 ${base}START.md
有課綱代碼請依 resources.lessons 比對 code 或 alias，否則按主題讀 browse_list。查明原始來源、年份、範圍、單位、分母及限制。只列來源的卡不能當作已取得數據。
請附卡號、原始網址和算法。同源資料不可重複加總，缺值不當零。相關不能證明因果。
需要製圖請用 Python。無法執行時從卡片 charts 核對年份、尺度、指標、圖種後原樣提供相符的 url，讓我在瀏覽器畫圖。無相符設定請明說，不得猜數字、來源、網址或假稱已製圖。
若讀不到網站請告訴我需要哪份 CSV 或資料卡文字。區分親自查證與附件提供的資訊。`
    if (fileURL) URL.revokeObjectURL(fileURL)
    el('personal').hidden = !question.value.trim()
    if (!el('personal').hidden) {
      fileURL = URL.createObjectURL(new Blob([el('request').value], {type:'text/plain;charset=utf-8'}))
      el('personal').href = fileURL
    }
  }
  form.addEventListener('input', update)
  let draft = ''
  el('undo').onclick = () => {
    question.value = draft
    el('undo').hidden = true
    question.focus()
    update()
  }
  document.querySelectorAll('[data-demo]').forEach(button => button.onclick = () => {
    if (question.value.trim() && ![...form.querySelectorAll('[data-demo]')].some(b => b.dataset.demo === question.value)) {
      draft = question.value
      el('undo').hidden = false
    }
    question.value = button.dataset.demo
    update()
  })
  question.oninvalid = () => {
    feedback.textContent = '請輸入教學問題，或先按一個範例。'
  }
  form.onsubmit = async event => {
    event.preventDefault()
    if (!question.value.trim()) {
      question.setCustomValidity('請輸入問題，或選一個範例。')
      question.reportValidity()
      return
    }
    const version = revision
    try {
      await navigator.clipboard.writeText(el('request').value)
      if (version === revision) feedback.textContent = '已複製！請開啟下方的 AI，貼上並送出。'
    } catch {
      if (version !== revision) return
      el('preview').open = true
      el('request').focus()
      el('request').select()
      feedback.textContent = '瀏覽器未允許自動複製。手機長按已選文字選「複製」，電腦按 Ctrl+C 或 ⌘C。'
    }
  }
  update()
})()
