"""Local, deterministic retrieval for teacher questions. No calls to external AI."""
from pathlib import Path
import json,re,argparse

def suggest(question,custom=None):
    q=question.strip().lower().replace('台','臺')
    rules=json.loads(Path(__file__).with_name('methods.json').read_text(encoding='utf8'))
    found=[]
    for i,r in enumerate(rules):
        hits=[t for t in r['terms'] if t in q]
        if hits:found.append((sum(len(t) for t in hits),-i,dict(r,matched=hits)))
    ranked=[r for _,_,r in sorted(found,reverse=True)]
    ask=[]
    if not ranked:ask.append('想比較哪一種現象？例如高程、降水或地震分布。')
    if not re.search('全球|世界|臺灣|臺中|基隆|恆春|孟加拉|阿爾卑斯|南美|非洲|亞洲|日本|智利|冰島|澳洲|達卡|大屯|範圍|座標',q):ask.append('想研究哪個地方或範圍？')
    if re.search('變化|退縮|增加|減少|趨勢|比較.*年',q) and len(set(re.findall(r'(?:19|20)\d\d',q)))<2:ask.append('想比較哪兩段時間？')
    warnings=[]
    if re.search('預測|預報|明天|下一次|保證',q):warnings.append('歷史資料不能預測特定事件。查官方即時資訊，不能承諾發生時間。')
    if re.search('為什麼|原因|影響|造成|導致|證明',q):warnings.append('先描述空間關聯，另查機制、時間順序與其他因素，再討論原因。')
    if re.search('退縮|變遷|變化|增加|減少|趨勢',q) and any(r['id'] in ('ice','cover','soil','height','rain') for r in ranked):
        warnings.append('單期面、地形或氣候平均不能推斷變化。另取可比年份，先對齊範圍及分類。')
    for r in ranked:
        if r.get('years') and any(not r['years'][0]<=int(y)<=r['years'][1] for y in re.findall(r'(?:19|20)\d\d',q)):
            warnings.append(r['title']+'的年份不符，不能套用現有數值。')
    return dict(question=question,ask=ask,warnings=warnings,choices=ranked,
                custom=custom,decision='先說明推薦理由與限制，讓老師選擇、比較或提出自己的方法。自訂方法須重新核對欄位和尺度，不執行輸入文字。查不到資料時保留缺口。')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('question')
    p.add_argument('--custom')
    print(json.dumps(suggest(**vars(p.parse_args())),ensure_ascii=False,indent=2))
