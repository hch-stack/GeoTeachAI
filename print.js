// Generated with print_svg.py. Keep the original chart and data entirely local.
;(() => {
 const source = "\"\"\"Monochrome companion for trusted SVG emitted by GeoTeachAI's Python renderers.\"\"\"\ndef print_svg(svg):\n    import re\n    if not svg.startswith('<svg') or not svg.endswith('</svg>'):\n        raise ValueError('缺少完整的圖表')\n    patterns={}\n    def tone(n):\n        return '#'+('%02x'%n)*3\n    def pattern(kind,bg=255,ink=35):\n        key=f'gt-{kind}-{bg}-{ink}'\n        lines={'up':'M-1 1L1 -1M0 8L8 0M7 9L9 7','down':'M-1 7L1 9M0 0L8 8M7 -1L9 1',\n               'grid':'M0 4H8M4 0V8','bars':'M0 4H8','vertical':'M4 0V8',\n               'cross':'M0 0L8 8M0 8L8 0'}\n        mark=(f'<path d=\"{lines[kind]}\" stroke=\"{tone(ink)}\" stroke-width=\"1.2\"/>' if kind in lines\n              else f'<circle cx=\"4\" cy=\"4\" r=\"1.65\" fill=\"{tone(ink)}\"/>')\n        patterns[key]=f'<pattern id=\"{key}\" patternUnits=\"userSpaceOnUse\" width=\"8\" height=\"8\"><rect width=\"8\" height=\"8\" fill=\"{tone(bg)}\"/>{mark}</pattern>'\n        return f'url(#{key})'\n    fills={}\n    def scale(colors,levels):\n        fills.update(zip(colors.split(),map(tone,levels)))\n    for ramp in ('e2f4ee 9edccd 53baae 1c8387 084b5e','e2f4ec 9bdcca 4cb9ab 167d82 084758'):\n        scale(ramp,[242,192,145,94,41])\n    scale('cce4f1 deefd5 a8cf9b f3e4ad d49a61 966748',[235,202,159,117,75,34])\n    scale('a5cce0 e3f0f3 eef3d7 bed6a3 95ba89 e6c386 ac7956 e9dcce',[244,217,187,156,124,92,60,30])\n    scale('479ba4 98cecc 1b797c e79b50 126858 a75220 e87839 c75423 086889 ce401d',[176,185,50,168,50,170,30,20,220,20])\n    for c in ['dadfe0','d7dddd','e5e8e3']:\n        fills[c]=pattern('up')\n    fills.update({'e8f2ee':tone(236),'914609':pattern('down',60,255),'edb461':pattern('down',196,20),\n                  'f7f5ed':'#fff','78c7cd':'#aaa','14537b':'#222'})\n    cover=[tone(45),pattern('vertical'),tone(185),pattern('bars'),pattern('grid',115,255),\n           tone(130),tone(245),tone(85),pattern('dots'),pattern('cross'),pattern('dots',80,255)]\n    for palette in ('09613e af7844 c1cf62 efb434 bd4356 a9a5a0 c4ebf0 236fa2 37a6a2 724990 f0cca0',\n                    '006400 ffbb22 ffec79 f392c9 b92e35 b4b4b4 eeFAff 0064c8 0096a0 00cf75 fae6a0'):\n        fills.update(zip(palette.lower().split(),cover))\n    contours='123963 1a72ac 4aaed4 182e2e 589b55 a89c24 d47d28 af491e 8c2743 49133b'.split()\n    lines={'ad421a':'9 5','12587a':'9 5','80439b':'8 3','733b96':'8 3','aa2764':'8 3',\n           '236354':'2 3','283c82':'6 4','858585':'2 4','1759ae':'3 2'}\n    gray={'8b9f9b':150,'748d8b':150,'32474c':135,'2161a0':60,'366cce':60,'1759ae':75,'858585':110}\n    series='117364 bf571c 4d56a0 8f376a 755426 386a92'.split()\n    marks='b93615 601775 044139 172283 853719 255ea3 612854 343b33'.split()\n    markers='573525 954490 d94213 cc4819 006987 c4233a 785311'.split()\n    def fallback(c):\n        if c in ('white','fff'):return '#fff'\n        if c in ('black','000'):return '#000'\n        if len(c)==3:c=''.join(x*2 for x in c)\n        v=round(sum(int(c[i:i+2],16)*w for i,w in [(0,.299),(2,.587),(4,.114)]))\n        return tone(255 if v>=235 else max(20,v-28))\n    def contour_path(d):\n        # Join contiguous triangle segments so dashes do not restart at every cell.\n        edges={}\n        for x,y in re.findall(r'M([.0-9,-]+)L([.0-9,-]+)',d):\n            if x==y:continue\n            edges.setdefault(x,set()).add(y)\n            edges.setdefault(y,set()).add(x)\n        chunks=[]\n        for origin in sorted(edges,key=lambda x:(len(edges[x])!=1,x)):\n            while edges[origin]:\n                p=origin\n                chunks.append('M'+p)\n                while edges[p]:\n                    q=min(edges[p])\n                    edges[p].remove(q)\n                    edges[q].remove(p)\n                    chunks.append('L'+q)\n                    p=q\n        return ''.join(chunks)+d[d.rindex('M816,'):]\n    def recolor(m):\n        tag,attrs=m[1],m[2]\n        if tag in ('text','svg','g'):\n            attrs=re.sub(r' fill=\"(?!none)[^\"]+\"',' fill=\"#111\"',attrs)\n            return '<'+tag+attrs+'>'\n        colors={k:v.lstrip('#').lower() for k,v in re.findall(r' (fill|stroke)=\"(#[a-fA-F0-9]+|white|black)\"',attrs)}\n        f,s=colors.get('fill'),colors.get('stroke')\n        def attr(k,v):\n            nonlocal attrs\n            token=' '+k+'=\"'\n            if token in attrs:attrs=re.sub(token+'[^\"]*\"',token+str(v)+'\"',attrs)\n            else:attrs=token+str(v)+'\"'+attrs\n        if f:\n            attr('fill',fills.get(f) or fallback(f))\n            if tag=='rect' and f in ('f7f5ed','e2f4ee','e2f4ec','eefaff','c4ebf0') and re.search(r' width=\"(16|17|19|22)\"',attrs) and re.search(r' height=\"(16|17|19|22)\"',attrs):\n                attr('stroke','#555')\n                attr('stroke-width','.6')\n            if f in ('086889','ce401d'):\n                attr('stroke','#111' if f=='086889' else '#fff')\n                attr('stroke-width','1')\n            if f in series and tag=='rect':\n                attr('stroke-dasharray',['30 1','9 4','2 3','9 3 2 3','12 5','3 3'][series.index(f)])\n            if f in marks+markers and tag in ('circle','rect'):\n                i=(marks if f in marks else markers).index(f)\n                a=dict(re.findall(r' (\\w+)=\"([^\"]+)\"',attrs))\n                x,y=(a['cx'],a['cy']) if tag=='circle' else (float(a['x'])+8,float(a['y'])+8)\n                r=float(a.get('r',6))\n                shape=['M-1 0A1 1 0 1 0 1 0A1 1 0 1 0 -1 0Z','M0 -1.2L1 1H-1Z','M-1 -1H1V1H-1Z','M0 -1.2L1 0L0 1.2L-1 0Z'][i%4]\n                key = ' data-part=\"legend\"' if 'data-part=\"legend\"' in attrs else ''\n                return f'<path transform=\"translate({x} {y}) scale({r})\"{key} d=\"{shape}\" fill=\"{(\"#111\" if i<4 else \"#fff\")}\" stroke=\"#111\" stroke-width=\".28\"'+('/>' if attrs.endswith('/') else '>')\n            if f in gray or f in ('aa0751','2161a0','366cce','80439b','733b96','aa2764','236354','283c82'):\n                attr('fill',tone(gray.get(f,20)))\n                if f in lines or f=='aa0751':\n                    attr('fill','none')\n                    attr('stroke',tone(gray.get(f,20)))\n                    attr('stroke-width','2')\n                    if f in lines:attr('stroke-dasharray',lines[f])\n        if s and f not in ('086889','ce401d'):\n            attr('stroke',tone(gray[s]) if s in gray else fallback(s))\n            if s in lines:attr('stroke-dasharray',lines[s])\n            if s in ('52787b','537674','59817f','486b76'):\n                attr('stroke','#444')\n                if 'stroke-width=\".45\"' in attrs:attr('stroke-width','.62')\n            if s in contours and 'M816,' in attrs:\n                i=contours.index(s)\n                attr('stroke','#111' if i<5 else '#666')\n                attr('stroke-width','1.35' if i<5 else '2.25')\n                if i%5:\n                    attr('stroke-dasharray',['','8 4','2 3','10 3 2 3','4 3'][i%5])\n                    attr('d',contour_path(re.search(r' d=\"([^\"]+)\"',attrs)[1]))\n        return '<'+tag+attrs+'>'\n    # Preserve titles, labels and source text. Only change legends written by the renderer.\n    def convert(m):\n        result=recolor(m)\n        if result.startswith('<path transform=') and m[1]=='circle' and m[3]:\n            return result+m[3].replace('</circle>','</path>')\n        return result+(m[3] or '')\n    # Link each bounding rectangle to its legend even without the series colours.\n    for i,c in enumerate(series):\n        if f'fill=\"#{c}\" fill-opacity=\".12\"' not in svg:continue\n        svg=re.sub(r'(<text [^>]*fill=\"#'+c+r'\">)',lambda m:m[1]+str(i+1)+' · ',svg)\n        def number(m):\n            x,y=float(m[1]),float(m[2])\n            return m[0]+f'<text x=\"{x+3}\" y=\"{y+16}\" font-size=\"14\">{i+1}</text>'\n        svg=re.sub(r'<rect x=\"([^\"]+)\" y=\"([^\"]+)\" [^>]*fill=\"#'+c+r'\" fill-opacity=\".12\"[^>]*><title>[^<]*</title></rect>',number,svg)\n    out=re.sub(r'<(svg|text|g|path|polyline|polygon|circle|rect|line)\\b([^>]*?)>((?:<title>[^<]*</title>)?</circle>)?',convert,svg)\n    for old,new in [('灰色缺值','斜線缺值'),('灰色為缺值，界外留白','斜線為缺值，界外留白'),\n                    ('灰色為缺資料，淡綠為有資料。','斜線為缺資料，淺灰為有資料。'),\n                    ('圓面積與數值成正比，灰色未列，淡綠無圓為零。','圓面積與數值成正比，斜線未列，淺灰無圓為零。'),\n                    ('登記總數之差，非比率。橙色為負，藍色為正，米白為零。','登記總數之差，非比率。反斜線為負，灰階為正，白色為零。'),\n                    ('紅圈 · 河流環域內','實線圈 · 河流環域內'),('藍圈 · 環域外','虛線圈 · 環域外'),('灰圈 · ','點線圈 · ')]:\n        out=out.replace('>'+old,'>'+new)\n    defs=''.join(v for k,v in patterns.items() if 'url(#'+k+')' in out)\n    return out.replace('>','><defs>'+defs+'</defs>',1) if defs else out\n"
 const booted = new WeakSet()
 const css = document.createElement('style')
 css.textContent = `
   .gt-print {display:inline-flex;gap:.45rem;flex-wrap:wrap;vertical-align:middle;max-width:100%;margin:.35rem .2rem}
   [hidden]+.gt-print,.gt-print[hidden]{display:none!important}
   .gt-print button{font:600 .94rem/1.4 system-ui,sans-serif;border:1px solid #466453;border-radius:.65rem;background:white;color:#203e30;padding:.65rem .85rem;cursor:pointer;width:auto;min-height:44px;margin:0}
   .gt-print button:hover,.gt-print button:focus-visible{color:#111;background:#edf4ec}
   .gt-print [role=status]:empty{display:none}
   dialog.gt-student{box-sizing:border-box;width:min(94vw,900px);max-height:92vh;margin:auto;padding:clamp(12px,3vw,24px);border:none;border-radius:16px;background:#f7faf6;color:#153b32;text-align:left;font:16px/1.5 system-ui,sans-serif;overflow:auto}
   .gt-student::backdrop{background:#112d29a6}
   .gt-student header,.gt-student footer,.gt-student fieldset{display:flex;align-items:center;flex-wrap:wrap;gap:.65rem;background:none;color:inherit;padding:0;margin:0;border:0;position:static}
   .gt-student header{justify-content:space-between;font-size:1.25rem}
   .gt-student fieldset{margin:12px 0 0;min-width:0}
   .gt-student legend{font-weight:600;margin-bottom:.35rem}
   .gt-student label{display:inline-flex;align-items:center;gap:5px;width:auto;color:inherit;margin:0;min-height:40px;cursor:pointer}
   .gt-student input{width:19px;height:19px;accent-color:#245040;margin:0}
   .gt-student select,.gt-student button,.gt-student a{background:white;color:#20513f;border:1px solid #537563;border-radius:9px;cursor:pointer;font:600 1rem/1.4 system-ui;padding:9px 12px;text-decoration:none;width:auto;margin:0}
   .gt-student a{background:#245040;color:white}
   .gt-student [hidden]{display:none!important}
   .gt-student p{font-size:.9rem;margin:.4rem 0 .8rem;color:#45584d}
   .gt-student img{width:100%;max-height:48vh;object-fit:contain;background:white;margin-bottom:8px}
   @media print{.gt-print{display:none}}
 `
 document.head.append(css)
 function preview(url,name) {
   const win = window.open('','_blank')
   if(!win) throw Error('請允許開啟預覽視窗，或先下載黑白版。')
   win.opener=null
   const doc=win.document
   doc.title=name
   const style=doc.createElement('style')
   const btn=doc.createElement('button')
   btn.textContent='列印或另存 PDF'
   btn.disabled=true
   btn.onclick=()=>win.print()
   const img=doc.createElement('img')
   img.alt=name
   img.onload=()=>{
     const landscape=img.naturalWidth>img.naturalHeight
     style.textContent=`
       body{margin:0;text-align:center;background:#eef1ed}button{margin:12px;padding:12px 24px;border:0;border-radius:8px;background:#244e35;color:white;font:600 1rem sans-serif;cursor:pointer}
       img,canvas{display:block;width:min(100%,1200px);margin:auto;background:white}
       @page{size:A4 ${landscape?'landscape':'portrait'};margin:10mm}
       @media print{body{background:white}button{display:none}img,canvas{width:100%;height:${landscape?188:275}mm;object-fit:contain;print-color-adjust:exact}}
     `
     // Render at A4 print resolution. Large vector coastlines can otherwise
     // produce enormous print jobs. The downloadable SVG remains vector.
     const sheet=doc.createElement('canvas')
     const scale=Math.min((landscape?3272:2220)/img.naturalWidth,(landscape?2220:3272)/img.naturalHeight)
     sheet.width=Math.max(1,Math.round(img.naturalWidth*scale))
     sheet.height=Math.max(1,Math.round(img.naturalHeight*scale))
     const ctx=sheet.getContext('2d')
     if(ctx){
       ctx.fillStyle='white'
       ctx.fillRect(0,0,sheet.width,sheet.height)
       ctx.drawImage(img,0,0,sheet.width,sheet.height)
       sheet.setAttribute('aria-label',name)
       img.replaceWith(sheet)
     }
     btn.disabled=false
   }
   doc.head.append(style)
   doc.body.append(btn,img)
   img.onerror=()=>{btn.textContent='預覽載入失敗，請改用 SVG'}
   img.src=url
 }
 // Only process SVG generated by our renderers. Never insert it as page HTML.
 function exercise(svg, options) {
   const doc=new DOMParser().parseFromString(svg,'image/svg+xml')
   if(doc.querySelector('parsererror') || !doc.querySelector('[data-part~="title"]'))
     throw Error('圖表版本尚未更新，請重新整理網頁後再製圖。')
   doc.querySelectorAll('title,desc,metadata').forEach(n=>n.remove())
   options.ranking=options.place || options.value
   for(const el of doc.querySelectorAll('[data-part]')){
     if(el.getAttribute('data-part').split(' ').some(key=>options[key]===false))el.remove()
     else el.removeAttribute('data-part')
   }
   // Each contour shares its stroke and dash phase with its legend sample.
   for(const el of doc.querySelectorAll('[data-key-tail]')){
     if(!options.legend)el.setAttribute('d',el.getAttribute('d').replace(/M816,[\d.]+h36$/,''))
     el.removeAttribute('data-key-tail')
   }
   return new XMLSerializer().serializeToString(doc.documentElement)
 }
 function student(svg, getMono){
   const modal=document.createElement('dialog')
   modal.className='gt-student'
   modal.setAttribute('aria-labelledby','gt-student-title')
   modal.innerHTML=`
     <header><strong id="gt-student-title">學生練習版</strong><button type="button">關閉</button></header>
     <fieldset><legend>想讓學生看到什麼？</legend>
       <label><input type="checkbox" name="title">圖名</label>
       <label><input type="checkbox" name="place">地名</label>
       <label><input type="checkbox" name="value">數值</label>
       <label><input type="checkbox" name="legend" checked>圖例</label>
     </fieldset>
     <p>只切換原圖已有的標示。圖名可能含地名，圖例包含級距。保留資料來源與授權，出題前請核對預覽。</p>
     <label>練習版樣式 <select><option>黑白印刷</option><option>彩色</option></select></label>
     <p role="status"></p>
     <img alt="學生練習版預覽">
     <footer><a>下載練習版 SVG</a><button type="button">列印練習版或另存 PDF</button></footer>`
   const img=modal.querySelector('img'),save=modal.querySelector('a'),print=modal.querySelector('footer button')
   const msg=modal.querySelector('[role=status]'),style=modal.querySelector('select')
   let url,mono
   function release(){
     if(url){
       const previous=url
       setTimeout(()=>URL.revokeObjectURL(previous),30000)
       url=null
     }
   }
   function update(){
     release()
     save.hidden=print.hidden=img.hidden=true
     save.removeAttribute('href')
     msg.textContent=''
     try{
       const options=Object.fromEntries([...modal.querySelectorAll('input')].map(i=>[i.name,i.checked]))
       const color=style.selectedIndex===1
       if(!color && !mono)mono=getMono()
       const data=exercise(color?svg:mono,options)
       url=URL.createObjectURL(new Blob([data],{type:'image/svg+xml;charset=utf-8'}))
       save.download='學生練習版-'+(color?'彩色':'黑白')+'.svg'
       img.src=save.href=url
       save.hidden=print.hidden=img.hidden=false
     }catch(e){msg.textContent=e.message}
   }
   modal.onchange=update
   modal.querySelector('header button').onclick=()=>modal.close()
   print.onclick=()=>{try{preview(url,save.download)}catch(e){msg.textContent=e.message}}
   modal.onclose=()=>{release();modal.remove()}
   document.body.append(modal)
   modal.showModal()
   update()
 }
 window.attachPrint = (original,py,svg,filename) => {
   const group=document.createElement('span')
   group.className='gt-print'
   const info=document.createElement('span')
   info.setAttribute('role','status')
   const name=(filename||original.download||'GeoTeachAI.svg').replace(/\.svg$/i,'')+'-黑白.svg'
   let converted,monoText
   function getFile(){
     if(!converted){
       if(!booted.has(py)){py.runPython(source);booted.add(py)}
       py.globals.set('_gt_original',svg)
       try{
         monoText=py.runPython('print_svg(_gt_original)')
         converted=new Blob([monoText],{type:'image/svg+xml;charset=utf-8'})
       }finally{py.globals.delete('_gt_original')}
     }
     return converted
   }
   for(const title of ['下載黑白版 SVG','列印預覽']){
     const button=document.createElement('button')
     button.type='button'
     button.textContent=title
     button.onclick=()=>{
       info.textContent=''
       try{
         const url=URL.createObjectURL(getFile())
         setTimeout(()=>URL.revokeObjectURL(url),120000)
         if(title==='列印預覽')preview(url,name)
         else{
           const link=document.createElement('a')
           link.href=url
           link.download=name
           link.click()
         }
       }catch(error){
         info.textContent=error.message.startsWith('請允許')?error.message:'黑白版產生失敗，請重新製圖。'
         console.error(error)
       }
     }
     group.append(button)
   }
   const practice=document.createElement('button')
   practice.type='button'
   practice.textContent='學生練習版'
   practice.onclick=()=>student(svg,()=>{getFile();return monoText})
   group.append(practice,info)
   if(original.nextElementSibling?.classList.contains('gt-print'))original.nextElementSibling.remove()
   original.after(group)
 }
})()
