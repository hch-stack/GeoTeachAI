from pathlib import Path
import re
import unittest
from collections import Counter
from decimal import Decimal
from inquiry37 import read, ROOT, LINK
from verify37 import pair

class MultiSource(unittest.TestCase):
    def test_inventory(self):
        src=read('api/cards.json')
        cards=read(ROOT/'index.json')['cards']
        self.assertEqual(set(src),set(cards))
        found=Counter()
        for file in ROOT.glob('*.txt'):
            self.assertLessEqual(file.stat().st_size,32000)
            if not re.fullmatch(r'[a-z]+-\d+.txt',file.name):continue
            body=file.read_text()
            topic=file.name.split('-')[0]
            listing=(ROOT/(topic+'.txt')).read_text()
            self.assertIn(LINK+file.name,listing)
            for k in re.findall(r'^【([A-Za-z0-9_-]+)】',body,re.M):
                found[k]+=1
                start=body.index('【'+k+'】'+cards[k]['title']+'\n')
                stop=body.index('【結束 '+k+'】',start)
                section=body[start:stop]
                self.assertIn(k+' '+cards[k]['title'],listing)
                self.assertEqual(cards[k]['file'],LINK+file.name)
                self.assertEqual(cards[k]['access'],src[k]['access'])
                self.assertEqual(src[k]['browse'],topic)
                r=read('review/'+k+'.json')
                self.assertIn(r['status'],section)
                if r.get('candidate'):self.assertIn(r['candidate']['url'],section)
                if cards[k]['access']=='csv':
                    rows=read('api/'+k+'.json')
                    self.assertEqual(section.splitlines()[-len(rows):],[' | '.join(x) for x in rows])
                elif cards[k]['access']=='source':
                    self.assertIn('僅列來源',section)
                    for url in src[k]['links']:self.assertIn(url,section)
                else:self.assertIn('須連線查原值',section)
        self.assertEqual(found,Counter(cards.keys()))

    def test_independent_months(self):
        ref=read('review/independent.json')
        rows=[s.split() for s in (ROOT/'co2.txt').read_text().splitlines() if re.match(r'^\d{4}-\d\d ',s)]
        self.assertEqual(len(rows),411)
        self.assertEqual(len({r[0] for r in rows}),len(rows))
        for (m,x,y,v),(month,a,b,d,*_) in zip(rows,ref['sample']):
            self.assertEqual([m,float(x),float(y),float(v)],[month,a,b,d])
            self.assertNotIn(m,ref['excluded'])
            self.assertEqual(Decimal(x)-Decimal(y),Decimal(v))
        line='2021 3 2021.2 417.61 417 30 1 1'
        csv='2021,03,12,2021.2,417.10,415,0,0,0,0,MLO'
        self.assertEqual(pair(line,csv)['2021-03'][2],Decimal('0.51'))
        self.assertEqual(pair(line,csv.replace('MLO','ABC')),{})
        self.assertEqual(pair(line.replace('30 1','0 1'),csv),{})
        with self.assertRaises(ValueError):pair(line+'\n'+line,csv)

    def test_aggregates(self):
        entry=Path('ready.txt').read_text()
        self.assertIn(LINK+'start.txt',entry)
        self.assertIn('同源核算',entry)
        self.assertNotIn('v36',entry)
        for n,_,ha,kg in read('api/FARMRICEC.json'):
            total=sum(int(r[3]) for r in read('api/FARMRICET.json') if r[0].startswith(n))
            self.assertIn(f'{n}/{ha}/{kg}/{total}',entry)
        self.assertIn('基隆 25.133314 26.7 22.8 356.6 327.8 349.8 3589.7',entry)
        self.assertIn('高屏溪/171/3256.85',entry)
        self.assertIn('id="multi"',Path('handoff.html').read_text())

    def test_short_reader(self):
        text=Path('ready.txt').read_text()
        first=text.encode()[:4096].decode('utf8','ignore')
        self.assertIn('/Taiwan_precp.html',first)
        rice=read('api/ready/FARMRICEC.json')
        url=next(r['url'] for r in rice['routes'] if r['params']['metric']=='稻穀總產量')
        self.assertIn(url,first)
        self.assertEqual(1,text.count(url))
        values=[(n[3:],kg) for n,_,_,kg in read('api/FARMRICET.json') if n.startswith('花蓮縣')]
        self.assertIn(' '.join(n+kg for n,kg in values),first)
        self.assertEqual(sum(int(kg) for _,kg in values),int(next(row[3] for row in rice['rows'] if row[0]=='花蓮縣')))
