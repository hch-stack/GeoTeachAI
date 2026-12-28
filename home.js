const topics = document.querySelector('#topics')
function showTopics() {
  topics.open = true
  topics.scrollIntoView()
  topics.querySelector('summary').focus({preventScroll:true})
}
document.querySelector('a[href="#topics"]').onclick = showTopics
if (location.hash === '#topics') showTopics()
const menu = document.querySelector('.menu')
document.addEventListener('click', e => {
  if (!menu.contains(e.target)) menu.open = false
})
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && menu.open) {
    menu.open = false
    menu.querySelector('summary').focus()
  }
})

// Show the whole chart first, retaining horizontal inspection on small screens.
const plot = document.querySelector('#studio .plot')
const output = document.getElementById('output')
const zoom = document.createElement('button')
zoom.type = 'button'
zoom.className = 'alt chart-zoom'
zoom.setAttribute('aria-controls','output')
function fitChart(enlarged) {
  plot.classList.toggle('enlarged',enlarged)
  zoom.textContent = enlarged ? '顯示全圖' : '放大圖表'
  plot.scrollLeft = 0
}
zoom.onclick = () => fitChart(!plot.classList.contains('enlarged'))
output.addEventListener('load', () => fitChart(false))
fitChart(false)
plot.before(zoom)
