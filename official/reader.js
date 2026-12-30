// Keep the full instructions and all 68+ links in the initial response.
{
  const form=document.querySelector('form')
  const instructions=document.querySelector('h2')
  const list=document.querySelector('ul')
  const quick=form.nextElementSibling.nextElementSibling
  const example=quick.querySelector('a')
  if(example)form.after(example)
  const box=document.createElement('details')
  const summary=document.createElement('summary')
  summary.textContent='AI 取用說明與 Python 下載'
  box.append(summary,quick)
  instructions.before(box)
  while(instructions.nextElementSibling?.matches('p'))box.append(instructions.nextElementSibling)
  instructions.remove()
  list.after(box)
  const input=document.createElement('input')
  input.type='search'
  input.placeholder='篩選指標，例如「人口」或「稻穀」'
  input.setAttribute('aria-label','篩選指標')
  const status=document.createElement('small')
  status.setAttribute('role','status')
  list.before(input,status)
  const clean=t=>t.normalize('NFKC').replaceAll('台','臺').replace(/\s/g,'').toLowerCase()
  input.oninput=()=>{
    let count=0
    for(const item of list.children){
      item.hidden=!clean(item.textContent).includes(clean(input.value))
      if(!item.hidden)count++
    }
    status.textContent=count?'符合 '+count+' 項':'找不到相符指標，請縮短關鍵字或搜尋全部資料。'
  }
}
import('../map-navigation.js')
