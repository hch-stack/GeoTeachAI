import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urljoin,urlsplit
from collections import Counter
import re

from reading import BASE, DIR, PAIRS

def load(name):
    return json.loads(Path(name).read_bytes())

class Page(HTMLParser):
    def __init__(self,path):
        super().__init__()
        self.links=[]
        self.parts=[]
        self.tables=[]
        self.base=BASE+str(path)
        self.feed(Path(path).read_text())
        self.close()
        self.text=''.join(self.parts)
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.links.append(urljoin(self.base,dict(attrs)['href']))
        if tag=='tbody':self.tables.append([])
        if tag=='tr' and self.tables:self.tables[-1].append([])
        if tag=='td' and self.tables:self.tables[-1][-1].append('')
        self.active=tag
    def handle_endtag(self,tag):
        self.active=None
    def handle_data(self,value):
        self.parts.append(value)
        if getattr(self,'active',None)=='td':self.tables[-1][-1][-1]+=value

class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards=load('api/cards.json')
        cls.catalog=load(DIR/'index.json')
        cls.root=Page('read.html')

    def test_public_start(self):
        for path in ('home.part','handoff.part','index.html','handoff.html'):
            self.assertIn('>'+BASE+'read.html</span>', Path(path).read_text())
        for path in ('START.md','llms.txt','ready.txt','investigate/start.txt'):
            self.assertIn(BASE+'read.html',Path(path).read_text()[:600])
        for path in ('api/guide.json','index.json'):
            self.assertEqual(load(path)['resources']['reading_index'],BASE+'read/index.json')
        for path in [Path('read.html'),*DIR.glob('*.html')]:
            self.assertLessEqual(path.stat().st_size,32000,path)
            self.assertNotIn('<script',path.read_text())
            self.assertIn(BASE+str(path),Path('sitemap.xml').read_text())
            for url in Page(path).links:
                self.assertTrue(url.startswith('https://'),url)
                if url.startswith(BASE):
                    local=urlsplit(url[len(BASE):]).path
                    if local:self.assertTrue(Path(local).is_file(),url)

    def test_two_click_coverage(self):
        found=Counter()
        self.assertEqual(len(self.catalog['topics']),11)
        for group in self.catalog['topics']:
            self.assertIn(group['url'],self.root.links)
            page=Page(group['url'].removeprefix(BASE))
            files=[u for u in page.links if u.startswith(BASE+'data/')]
            for url in files:
                card=Path(url).stem
                info=self.cards[card]
                self.assertEqual(info['url'],url)
                self.assertEqual(info['browse'],Path(group['url']).stem)
                self.assertIn(card+' '+info['title'],page.text)
                found[card]+=1
                final=Page(url.removeprefix(BASE))
                if info['access']=='csv':
                    self.assertIn(load('api/'+card+'.json'),final.tables,card)
                else:
                    self.assertFalse(final.tables,card)
                    self.assertTrue(set(info['links']).issubset(final.links),card)
        self.assertEqual(found,Counter(self.cards.keys()))

    def test_packs(self):
        for key,title,_,files,selected,_ in PAIRS:
            path='read/'+key+'.html'
            self.assertIn(BASE+path,self.root.links)
            page=Page(path)
            self.assertIn(BASE+'handoff.html?cards='+selected+'#multi',page.links)
            for file in files:
                self.assertIn(Path(file).read_text().strip(),page.text,file)
        self.assertNotIn('臺中 467490',self.root.text)
        self.assertIn('臺中 467490',Page('read/fields.html').text)
        self.assertIn('臺南市 17919.54 124182690',Page('read/fields.html').text)

    def test_regional_data(self):
        page=Page('read/world.html')
        self.assertIn(page.base,self.root.links)
        self.assertIn(BASE+'data/C107.html',page.links)
        for url in page.links:
            if url.startswith(BASE+'data/'):
                k=Path(url).stem
                self.assertEqual(self.cards[k]['access'],'csv')
                self.assertIn(self.cards[k]['links'][0],page.links)
                self.assertIn(self.cards[k]['limit'],page.text)
                self.assertIn('\n'.join(' | '.join(row) for row in load('api/'+k+'.json')),page.text)
