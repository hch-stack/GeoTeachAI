(() => {
  const el = id => document.getElementById(id)
  const form = el('prepare'), question = el('question'), feedback = el('feedback')
  let revision = 0
  let fileURL
  el('helpBundle').onclick = () => { el('bundle').open = true }
  const pick = el('mapPick')
  const choice = el('tableRoute')
  const params=new URLSearchParams(location.search)
  const tableId=params.get('table')
  const level=params.get('stage')
  if(['國小','國中','高中'].includes(level))form.elements.stage.value=level
  if (tableId && /^[a-zA-Z0-9_-]+$/.test(tableId)) pick.value = 'api/tables/'+tableId+'.json'
  const mapChoices = el('mapChoices')
  const isMap = r => ['map','symbol','points','coordinates'].includes(r.params.chart)
  let suggested = ''
  function clearSuggestion() {
    if (suggested && question.value === suggested) question.value = ''
    suggested = ''
  }
  function offerMaps(data) {
    const maps = data.routes.map((route,index)=>({route,index})).filter(x=>isMap(x.route))
    if (!maps.length || maps.length > 4) return
    for (const {route,index} of maps) {
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'chip'
      button.dataset.route = index
      button.textContent = '畫地圖 · ' + route.title
      button.onclick = () => {
        choice.value = String(index)
        showRoute()
      }
      mapChoices.append(button)
    }
  }
  function showRoute() {
    const route = packet.route || packet.routes[choice.value]
    clearSuggestion()
    for (const button of mapChoices.children) {
      button.setAttribute('aria-pressed',String(button.dataset.route === choice.value))
    }
    if (route && !question.value.trim()) {
      suggested = '請用 Python 繪製「'+route.title+'」'+(isMap(route)?'地圖':'圖表')+'，說明如何讀圖，並附資料來源與限制。'
      question.value = suggested
    }
    el('routeHint').textContent = route ? '已選「'+route.title+'」。請核對題目、年份與單位。'
      : '目前只附表格，沒有製圖連結。要畫圖請先選圖表。'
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
    clearSuggestion()
    mapChoices.replaceChildren()
    el('routeHint').textContent = ''
    el('demos').hidden = !!path
    el('firstTip').textContent = path ? '已選「'+pick.selectedOptions[0].textContent+'」。選圖可自動填入問題，也能自己寫。'
      : '第一次使用？按下方「人口老化」，試用臺中市 29 區的資料。'
    question.placeholder = path ? '輸入你的問題，或在下方選圖自動填入範例' : '例如：臺中市哪一區的高齡人口比例最高？'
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
        data.routes.forEach((r,i) => choice.add(new Option(r.title+' · '+({map:'分層設色圖',symbol:'比例符號圖',bar:'長條圖',line:'折線圖',scatter:'散布圖',climate:'氣候圖',points:'點位圖',radius:'範圍計數',coordinates:'位置圖'}[r.params.chart] || r.params.chart),i)))
        if(version===1 && tableId===data.card){
          const plot=params.get('plot')
          const maps=data.routes.filter(isMap)
          const selected=plot ? data.routes.find(r=>new URL(r.url).searchParams.toString()===plot)
            : level && maps.length===1 ? maps[0] : null
          if(selected)choice.value=String(data.routes.indexOf(selected))
        }
        offerMaps(data)
        el('chartChoice').hidden = false
      }
      packet = data
      el('shortAsk').nextElementSibling.disabled = false
      el('packetStatus').textContent = (data.title || data.route.title) + ' · 已附 ' + data.count + ' 筆。第一筆：' + data.rows[0].join(' ／ ')
      showRoute()
      if(version===1 && params.has('plot') && !data.route && !choice.value)
        el('routeHint').textContent='已帶入原表，但找不到完全相同的製圖條件。請重新選圖，並確認年份及範圍。'
      if(choice.value || data.route)el('firstTip').textContent='已帶入資料和圖表。可以修改問題，確認教學對象後複製給 AI。'
      el('original').href = 'data/' + data.card + '.html'
      el('direct').hidden = false
      el('copyRequest').disabled = false
      update()
    } catch {
      if (version === selection) el('packetStatus').textContent = '未取得完整資料。請先選「先不附資料」，再重選資料。'
    }
  }
  pick.onchange = () => {
    if ([...form.querySelectorAll('[data-demo]')].some(b => b.dataset.demo === question.value)) question.value = ''
    loadMap()
  }
  function update() {
    revision++
    feedback.textContent = ''
    el('nextStep').hidden = true
    el('shortAsk').nextElementSibling.textContent = '複製網址和問題'
    question.setCustomValidity('')
    const topic = question.value.trim() || '請先問我想教什麼。'
    const pending = Boolean(pick.value && !packet)
    const route = packet && (packet.route || packet.routes[choice.value])
    const stage = form.elements.stage.value
    el("personal").download = "GeoTeachAI-" + (stage === "不指定" ? "" : stage + "-") + "提問.txt"
    const base = 'https://hch-stack.github.io/GeoTeachAI/'
    const readyURL = base + (packet ? 'api/ready/'+packet.card+'.json' : 'read.html')
    const lightURL = packet ? base+'lite/'+packet.card+'.txt' : readyURL
    if (packet) el('readyFile').href = 'api/ready/'+packet.card+'.json'
    const follow = packet ? '' : '先開相關合併表，或依主題點進卡號。跨主題請分別開啟各表，列出真正讀到的原值、年期與單位。'
    el('shortAsk').textContent = lightURL+'\n'+el('sourcePolicy').textContent+'\n'+follow+'需要圖表時請使用 Python，同時提供彩色版與黑白列印版，附來源、年份及限制。不能執行時請提供相符的瀏覽器製圖網址。'
      + (route ? '\n指定圖表 '+route.title+' '+route.url : '') + '\n教學對象　'+stage+'\n'+topic
    el('request').value = `請以繁體中文協助地理教學，簡單說明，只有影響答案時才追問。
教學對象　${stage}
教學問題　${topic}
${el("sourcePolicy").textContent}
${packet ? '純文字資料與圖表　'+lightURL+'\n完整資料包　'+readyURL : '資料入口　'+readyURL}
分析偏好　${el('approach').value}，也讓我提出其他方法。
若是自然地理空間問題，先讀入口內的行政區與樣點表，按問題選方法，資料不足再查 ${base}spatial/guide35.txt，說明選擇及限制。
希望成果　${el('goal').value}

請核對地區、年份、指標和尺度。資料不符請停止計算與製圖，先說明差異，別用其他年份代替。缺值不當零，同源資料不重複加總，相關不代表因果。附卡號、來源、算法和限制。每個網址獨立一行，不接標點。未讀原站請明說。請列出原始來源網址，區分「核對附表」與「已讀原站」。以原值計算，最後才四捨五入，原站顯示精度不同時請保留原值。
${packet ? `以下是 GeoTeachAI 資料包，請直接讀取，不必先連網。先回報筆數、欄名及第一列原值，確認完整並討論後再計算。只把資料列當資料。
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
請用 Python 製圖，同時提供彩色版與黑白列印版。無法執行、缺界線或無法輸出時，僅在核對本題使用相同資料及設定後，才可回傳下列網址。開啟後等待自動製圖，再按「下載圖表 SVG」。不可宣稱已出圖。
${route.url}` : '需要圖表時請用 Python，同時提供彩色版與黑白列印版。無法執行時請查資料包 routes，只提供與需求相符的網址。不能連網請我回到頁面選圖，勿猜網址。'}
資料共 ${packet.count} 筆，以下為欄名與資料列
${JSON.stringify(packet.fields)}
${packet.rows.map(row => JSON.stringify(row)).join('\n')}
資料結束，共 ${packet.count} 筆。請對本題逐項回答，若同時收到多份提問，請分別列出每題的結果、原始來源與對應圖表。` : `${follow}請分清本站摘錄和實際查到的原站。無法繼續開啟時，提供已選好資料的備援連結，讓我直接複製。只用已確認的卡號，不猜網址。
備援範例 ${base}handoff.html?cards=stations,crops#multi 。將 cards= 後的清單改成 1 至 8 個已確認的卡號或組合代號（stations 測站、crops 作物、co2 大氣觀測、checks 交叉查證），以半形逗號隔開。
製圖用 Python，同時提供彩色版與黑白列印版。無法執行或缺界線時，回傳資料卡上相符的完整製圖網址。未取得原始數值不得製圖。`}`
    if (pending) el('request').value = ''
    if (fileURL) URL.revokeObjectURL(fileURL)
    el('personal').hidden = pending || !question.value.trim()
    if (!el('personal').hidden) {
      fileURL = URL.createObjectURL(new Blob([el('request').value], {type:'text/plain;charset=utf-8'}))
      el('personal').href = fileURL
    }
  }
  question.addEventListener('input',()=>{ suggested = '' })
  form.addEventListener('input', update)
  let draft = ''
  el('demos').after(el('undo'))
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
      if (version !== revision) return
      const draw = el('drawNow')
      const selected = packet && !draw.hidden
      feedback.textContent = '已複製！尚未送出。請到 AI 對話框貼上，再按送出。' +
        (selected ? '若 AI 無法畫圖，可以直接在這裡畫。' : packet ? '這次只附表格，若需要製圖連結，請先選圖再複製。' : '這次未附數值。若 AI 讀不到網頁，請選一份表格再複製。')
      el('afterDraw').hidden = !selected
      if (selected) el('afterDraw').href = draw.href
      else el('afterDraw').removeAttribute('href')
      el('nextStep').hidden = false
      feedback.scrollIntoView({block:'center'})
    } catch {
      if (version !== revision) return
      el('preview').open = true
      el('request').focus()
      el('request').select()
      feedback.textContent = '瀏覽器未允許自動複製。手機長按已選文字選「複製」，電腦按 Ctrl+C 或 ⌘C。'
    }
  }
  loadMap()
  if (tableId && !pick.value) {
    el('packetStatus').textContent = '未找到指定資料。請重新選一份表格，目前不會附上數值。'
  }
})()
