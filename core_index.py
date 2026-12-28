"""Derive short topic directories from the local catalog."""
from core_build import read,save,base,groups
from collections import defaultdict
def publish():
    idx=read('core/index.json')
    lookup=defaultdict(dict)
    for row in read('core/search.json'):
        key,slug,group,theme,title,words=row
        lookup[group].setdefault(theme,{}).setdefault(slug,[]).append([key,title,words])
    guide=dict(entry=base+'read.html',instructions='選下方主題 → 依地區或類別找到卡號與批次 → 讀批次中的 json 或 csv。先核對期間、單位、適用限制及來源，再從 charts 選對應網址。同站比較請用 paired_json 對照相同月份，區域統計採官方彙總，鄉鎮全年登記數不可當作比率。若單檔無法讀取，回傳 page 讓瀏覽器自動取同版備份。不要把同源備份視為交叉查證。',topics=[],full=base+'core/index.json')
    for group,by_theme in lookup.items():
        themes=[]
        for i,(name,pages) in enumerate(by_theme.items()):
            url=base+'core/'+group+'-keys-'+str(i)+'.json'
            batches=[dict(url=base+'core/'+slug+'.json',cards=cards) for slug,cards in pages.items()]
            if len(batches)==1:url=batches[0]['url']
            else:save('core/'+group+'-keys-'+str(i)+'.json',dict(columns=['id','title','keywords'],batches=batches))
            themes.append(dict(name=name,url=url))
        save('core/'+group+'.json',themes)
        guide['topics'].append(dict(label=groups[group],count=idx['counts'][group],url=base+'core/'+group+'.json'))
    save('core/guide.json',guide)
if __name__=='__main__':publish()
