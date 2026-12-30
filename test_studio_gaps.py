import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from xml.etree.ElementTree import fromstring
import unittest
import chart
from print_svg import print_svg
from studio_catalog import read,SITE

class GapLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='section':
            self.key=attrs['id']
            self.cards[self.key]=[]
        if tag=='a' and attrs['href'].startswith(SITE+'?'):
            self.cards[self.key].append(attrs['href'])

class TestGapCharts(unittest.TestCase):
    def test_csv_alternatives(self):
        page=GapLinks()
        page.feed(Path('studio/gaps.html').read_text())
        pending={k for k,c in read('studio/catalog').items() if c['status']=='csv'}
        self.assertEqual(set(page.cards),pending)
        by_url={r['url']:r for r in read('api/charts')}
        for key,urls in page.cards.items():
            self.assertTrue(urls)
            rows=read('api/'+key)
            for url in urls:
                with self.subTest(key=key,url=url):
                    entry=by_url[url]
                    self.assertEqual(entry['params']['id'],key)
                    self.assertEqual(parse_qs(urlsplit(url).query)['id'],[key])
                    self.assertFalse(entry['geo'])
                    svg,_,_=json.loads(chart.render(entry,'',{},rows))
                    self.assertTrue(fromstring(svg).tag.endswith('svg'))
                    self.assertTrue(fromstring(print_svg(svg)).tag.endswith('svg'))
