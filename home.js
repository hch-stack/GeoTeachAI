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
