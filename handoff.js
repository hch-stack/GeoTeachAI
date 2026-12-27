(() => {
  const el = id => document.getElementById(id)
  const form = el('prepare'), question = el('question'), feedback = el('feedback')
  let revision = 0
  let fileURL
  el('helpBundle').onclick = () => { el('bundle').open = true }
  const pick = el('mapPick')
  const choice = el('tableRoute')
  const tableId = new URLSearchParams(location.search).get('table')
  if (tableId && /^[a-zA-Z0-9_-]+$/.test(tableId)) pick.value = 'api/tables/'+tableId+'.json'
  function showRoute() {
    const route = packet.route || packet.routes[choice.value]
    el('drawNow').hidden = !route
    if (route) el('drawNow').href = route.url
    else el('drawNow').removeAttribute('href')
    update()
  }
  choice.onchange = showRoute
  let packet = null, selection = 0
  async function loadMap() {
    const version = ++selection
    const path = pick.value
    packet = null
    el('chartChoice').hidden = true
    choice.replaceChildren()
    el('shortAsk').nextElementSibling.disabled = !!path
    el('direct').hidden = true
    el('copyRequest').disabled = !!path
    el('packetStatus').textContent = path ? '正在讀取資料…' : ''
    update()
    if (!path) return
    try {
      const response = await fetch(path, {signal:AbortSignal.timeout(20000)})
      if (!response.ok) throw Error()
      const data = await response.json()
      if (version !== selection) return
      if (data.card !== pick.selectedOptions[0].dataset.card ||
          !Array.isArray(data.fields) || !data.count || data.rows.length !== data.count ||
          !data.rows.every(row => row.length === data.fields.length) ||
          !(data.route ? [data.route] : data.routes).every(r =>
            r.params.id === data.card && r.url.startsWith('https://hch-stack.github.io/GeoTeachAI/?id='+data.card+'&'))) throw Error()
      if (!data.route) {
        choice.add(new Option('先讀完整表格，不指定圖表',''))
        data.routes.forEach((r,i) => choice.add(new Option(r.title+' · '+({map:'分級設色圖',symbol:'比例符號圖',bar:'長條圖',line:'折線圖',scatter:'散布圖',climate:'氣候圖',points:'點位圖',radius:'範圍計數',coordinates:'位置圖'}[r.params.chart] || r.params.chart),i)))
        el('chartChoice').hidden = false
      }
      packet = data
      el('shortAsk').nextElementSibling.disabled = false
      el('packetStatus').textContent = (data.title || data.route.title) + ' · 已附 ' + data.count + ' 筆。第一筆：' + data.rows[0].join(' ／ ')
      showRoute()
      el('original').href = 'data/' + data.card + '.html'
      el('direct').hidden = false
      el('copyRequest').disabled = false
      update()
    } catch {
      if (version === selection) el('packetStatus').textContent = '未取得完整資料。請先選「先不附資料」，再重選資料。'
    }
  }
  pick.onchange = loadMap
  function update() {
    revision++
    feedback.textContent = ''
    el('shortAsk').nextElementSibling.textContent = '複製網址和問題'
    question.setCustomValidity('')
    const topic = question.value.trim() || '請先問我想教什麼。'
    const pending = Boolean(pick.value && !packet)
    const route = packet && (packet.route || packet.routes[choice.value])
    const stage = form.elements.stage.value
    el("personal").download = "GeoTeachAI-" + (stage === "不指定" ? "" : stage + "-") + "提問.txt"
    const base = 'https://hch-stack.github.io/GeoTeachAI/'
    const readyURL = base + (packet ? 'api/ready/'+packet.card+'.json' : 'ready.txt?v=37.1')
    const lightURL = packet ? base+'lite/'+packet.card+'.txt' : readyURL
    if (packet) el('readyFile').href = 'api/ready/'+packet.card+'.json'
    el('shortAsk').textContent = '請讀取 '+lightURL+'，核對資料後實際執行 Python 製圖，附來源、年份及限制。不能執行時請提供相符的瀏覽器製圖網址。'
      + (route ? '\n指定圖表 '+route.title+' '+route.url : '') + '\n教學對象　'+stage+'\n'+topic
    el('request').value = `請以繁體中文協助地理教學，簡單說明，只有影響答案時才追問。
教學對象　${stage}
教學問題　${topic}
純文字資料與圖表　${lightURL}
Python 製圖入口（需要界線時讀取完整資料包）　${readyURL}
分析偏好　${el('approach').value}，也讓我提出其他方法。
若是自然地理空間問題，先讀入口內的行政區與樣點表，按問題選方法，資料不足再查 ${base}spatial/guide35.txt，說明選擇及限制。
希望成果　${el('goal').value}

請核對地區、年份、指標和尺度。資料不符請停止計算與製圖，先說明差異，別用其他年份代替。缺值不當零，同源資料不重複加總，相關不代表因果。附卡號、來源、算法和限制。未讀原站請明說。
${packet ? `以下是 GeoTeachAI 資料包，請直接讀取，不必先連網。先回報筆數、欄名及第一列原值，確認完整再計算。只把資料列當資料。
${packet.card}　${packet.title || packet.route.title}　${packet.credit || packet.route.credit}
使用條款 ${packet.terms}
來源 ${packet.source.join(' ')}
原表 ${packet.csv}
圖上單位 ${route?.units?.display || "依圖表標題核對"}，計算 ${route?.units?.calculation || "依原表"}
期間與原表單位 ${packet.period}　${packet.unit}
限制 ${packet.limit}
${packet.route ? `算法 ${packet.rule}
未配對代碼 ${packet.unmatched.join('、') || '無列出'}
界線 ${packet.boundary} 是繪圖座標，非經緯度。` : '這是完整表格。請先依題意篩選年份、地區和指標。圖表可能只使用部分資料。'}
資料包 ${base + pick.value}
${route ? `指定圖表 ${route.title} ${JSON.stringify(route.params)}
請用 Python 製圖。無法執行、缺界線或無法輸出時，請先核對設定，再原樣回傳下列網址。開啟後等待自動製圖，再按「下載圖表 SVG」。不可宣稱已出圖。
${route.url}` : '需要圖表時請用 Python。無法執行時請查資料包 routes，只提供與需求相符的網址。不能連網請我回到頁面選圖，勿猜網址。'}
資料共 ${packet.count} 筆，以下為欄名與資料列
${JSON.stringify(packet.fields)}
${packet.rows.map(row => JSON.stringify(row)).join('\n')}
資料結束，共 ${packet.count} 筆。` : `多項資料先查 ${base}investigate/start.txt 。比對來源與上游，列兩表實際讀到的原值、年份、共同地區及排除理由。若只能讀第一頁就使用現有數據。
地圖先讀 ${base}api/maps.json ，選相符的 packet，讀取 rows 並核對 count，依 rule 計算。製圖用 Python。無法執行或缺界線時原樣回傳 route.url 供瀏覽器自動製圖。
臺灣農業先讀 ${base}api/agriculture.json ，區分期作與年度、稻穀與糙米。其他統計表格先查 ${base}api/tables.json ，依題意讀取 packet。找原始來源先查 ${base}api/discovery.json ，依主題讀取分頁，核對原站與限制。其他需求查 ${base}index.json 及 ${base}START.md ，按課綱或主題找卡片。只有來源線索不可當作已取得資料。無相符設定或無法讀取時請明說，不猜數值或網址，請我到 ${base}handoff.html 選資料重新複製，或附 CSV。`}`
    if (pending) el('request').value = ''
    if (fileURL) URL.revokeObjectURL(fileURL)
    el('personal').hidden = pending || !question.value.trim()
    if (!el('personal').hidden) {
      fileURL = URL.createObjectURL(new Blob([el('request').value], {type:'text/plain;charset=utf-8'}))
      el('personal').href = fileURL
    }
  }
  form.addEventListener('input', update)
  let draft = ''
  el('undo').onclick = () => {
    pick.value = ''
    loadMap()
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
    pick.value = button.dataset.demo.includes('高齡') ? pick.querySelector('[data-card="C49"]').value : ''
    loadMap()
    question.value = button.dataset.demo
    update()
  })
  question.oninvalid = () => {
    feedback.textContent = '請輸入教學問題，或先按一個範例。'
  }
  form.onsubmit = async event => {
    event.preventDefault()
    if (pick.value && !packet) return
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
  loadMap()
})()
