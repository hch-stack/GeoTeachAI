"""Run from repository root with python test_scales.py (requires Node.js)."""
import json
import subprocess
from pathlib import Path

js = Path('studio.js').read_text()
plan = js[js.index('function mapPlan'):js.index('function previewScale')]
data = {name: json.loads(Path('geo/'+name+'.json').read_text())
        for name in ('county','town','world','continents')}
assert set(data['continents']) == {r[0] for r in data['world']}
cases = [
    ('auto', ['KOR','JPN'], '亞洲各國'),
    ('world', ['KOR','JPN'], '全球各國'),
    ('auto', ['CAN','JPN'], '全球各國'),
    ('auto', ['亞洲','南美洲'], '各洲比較'),
    ('auto', ['台中市東勢區','臺中市西區'], '臺中市鄉鎮市區'),
    ('auto', [r[1] for r in data['town']], '臺灣鄉鎮市區'),
    ('auto', [r[1] for r in data['county']], '臺灣縣市'),
    ('auto', ['台北市','臺北市'], None),
    ('auto', ['JPN','臺北市'], None),
    ('continent', ['JPN','CAN'], None),
    ('auto', ['ZZZ','CAN'], None),
]
source = plan + '''
const continents=require('./geo/continents.json')
let choice
const $=()=>({value:choice})
for(const [mode,keys,label] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
 choice=mode
 const result=mapPlan(keys)
 if(label===null?!result.error:result.label!==label)throw Error(JSON.stringify(result))
}
'''
subprocess.run(['node','-e',source],input=json.dumps(cases),text=True,check=True)
print('PASS',len(cases),'scale cases')
