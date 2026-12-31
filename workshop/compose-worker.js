// One isolated interpreter per request. A cancelled render cannot replace a later map.
self.onmessage=async ({data})=>{
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
 let hint='無法載入 Python。請確認網路可連線至 jsDelivr，或改用現成底圖。'
 try{
  const code=fetch('compose.py').then(r=>{if(!r.ok)throw Error();return r.text()})
  importScripts(base+'pyodide.js')
  const py=await loadPyodide({indexURL:base})
  const packages=['shapely']
  if(data.center)packages.push('pyproj')
  if(data.layers.includes('等高線'))packages.push('pillow','contourpy')
  await py.loadPackage(packages)
  py.globals.set('request_json',JSON.stringify(data))
  hint='圖資讀取或製圖失敗。請檢查連線，或調整範圍後重試。'
  postMessage(await py.runPythonAsync((await code)+'\nawait browser(request_json)'))
 }catch(err){
  console.error(err.message)
  const line=err.message?.match(/ValueError: ([^\n]+)/)?.[1]
  postMessage(JSON.stringify({error:line&&/[\u4e00-\u9fff]/.test(line)?line:hint}))
 }
}
