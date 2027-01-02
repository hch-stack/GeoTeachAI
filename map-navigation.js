// Navigation for readers only. Existing entry URLs remain usable without this module.
const base=new URL('./',import.meta.url)
const sheet=document.createElement('link')
sheet.rel='stylesheet'
sheet.href=new URL('map-navigation.css',base)
document.head.append(sheet)
const modes=[
  ['studio.html','統計地圖','M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5'],
  ['blank.html','空白底圖','M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16'],
  ['./?custom=1#map','自備資料','M12 16V3 M7 8l5-5 5 5 M4 15v6h16v-6']
]
export function modeBar(target,selected){
  if(!target || document.querySelector('.map-modes'))return
  const bar=document.createElement('div')
  bar.className='map-modes'
  bar.setAttribute('role','navigation')
  bar.setAttribute('aria-label','選擇製圖方式')
  modes.forEach(([href,label,path])=>{
    const item=document.createElement(href===selected?'span':'a')
    if(href===selected)item.setAttribute('aria-current','page')
    else item.href=new URL(href,base)
    item.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="'+path+'"/></svg>'
    item.append(label)
    bar.append(item)
  })
  if(!location.pathname.endsWith('/official/start.html')){
    const taiwan=document.createElement('a')
    taiwan.className='tw-quick-map'
    taiwan.href='https://map.hgeoh.com/zh-tw/'
    taiwan.target='_blank'
    taiwan.rel='noopener noreferrer'
    taiwan.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="M14 4h6v6M20 4l-9 9M10 5H4v15h15v-6"/></svg>臺灣地圖'
    taiwan.title='快速製作臺灣地圖｜等高線、通用電子地圖、經建版地形圖、衛星影像（另開分頁）'
    taiwan.setAttribute('aria-label',taiwan.title)
    bar.classList.add('with-taiwan')
    bar.append(taiwan)
  }
  target.before(bar)
}
if(location.pathname.endsWith('/blank.html')){
  modeBar(document.querySelector(document.documentElement.classList.contains('atlas-view')?'#atlas .head':'#legacy .head'),'blank.html')
  const jump=document.querySelector('.row.head a[href="studio.html"]')
  if(jump)jump.remove()
  const charts=document.querySelector('header a[href="charts.html"]')
  if(charts)charts.textContent='製圖'
}
if(location.pathname.endsWith('/official/start.html')){
  modeBar(document.querySelector('h1'))
  const back=document.createElement('a')
  back.href=new URL('charts.html#catalog',base)
  back.style.display='block'
  back.textContent='從現成資料找圖 →'
  document.querySelector('h1').after(back)
}
