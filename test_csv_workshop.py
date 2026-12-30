import csv
import json
from pathlib import Path
import subprocess
import unittest


class WorkshopCSV(unittest.TestCase):
    def test_verified_series_and_joins(self):
        js = Path('official-csv.js').read_text()+"""
import assert from 'node:assert/strict'
import fs from 'node:fs'
const read=p=>JSON.parse(fs.readFileSync(p+'.json'))
const files=""" + json.dumps({p.stem:list(csv.reader(p.read_text(encoding='utf-8-sig').splitlines())) for p in Path('official').glob('*.csv')},ensure_ascii=False)+"""
for(const [name,rows] of Object.entries(files)){
 const data=inspect(rows)
 assert.equal(data.values.size,name.startsWith('world')?206:name.startsWith('forest')?212:22)
 match(data,inspect([rows[0],...rows.slice(1).reverse()]))
 const change=structuredClone(rows)
 change[1][1]='0.0001'
 assert.throws(()=>match(data,inspect(change)))
 for(const [col,value] of [[0,rows[2][0]],[1,''],[1,'=2+3'],[3,'2001'],[7,'http://example.org']]){
  const bad=structuredClone(rows)
  bad[1][col]=value
  assert.throws(()=>inspect(bad))
 }
 for(const [other,raw] of Object.entries(files)){
  const b=inspect(raw)
  if(data.title===b.title&&data.year>b.year){
   const diff=combine(data,b)
   assert.ok(diff.delta)
   assert.equal(diff.values.length,data.values.size)
   for(const [k,n] of diff.values)assert.ok(Math.abs(+n-(+data.values.get(k)-Number(b.values.get(k))))<1e-9)
  }else if(data.year===b.year&&data.title!==b.title&&(data.unit==='%')===(b.unit==='%')){
   const joined=combine(data,b)
   assert.ok(!joined.delta)
   assert.equal(joined.values.length,data.unit==='%'?205:22)
   assert.equal(joined.excluded.length,data.unit==='%'?8:0)
  }
 }
 if(!['taiwan','income'].includes(name))continue
 const base=read('studio-tw/'+(name==='income'?'TWIG2022':'TWCR2024'))
 const out=new Map(difference(data,base))
 for(const [k,y,v] of base)assert.equal(+out.get(k),+((+data.values.get(k))-(+v)).toFixed(2))
 assert.throws(()=>difference(data,base.slice(1)))
}
const census=read('api/C08')
const series={year:'2025',values:new Map(census.map(([name,y,n])=>[name,n]))}
assert.ok(share(series,census).every(([,n])=>n==='100'))
series.values.set(census[0][0],'999999999')
assert.throws(()=>share(series,census))
"""
        subprocess.run(['node','--input-type=module'],input=js,text=True,check=True)
