import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import monitor as m

class Checks(unittest.TestCase):
    def test_values(self):
        data={('A','2022'):1.0,('B','2022'):2.1}
        expected=[('test',k,'2022',v) for k,v in zip('ABC',[1,2,3])]
        rows=m.compare(data,expected,'url')
        self.assertEqual([r[0] for r in rows],['數值改變','缺值'])
        self.assertEqual(rows[0][-2:],[2,2.1])

    def test_status(self):
        for code,expected in [(200,'可連線'),(404,'疑似失效'),(410,'疑似失效'),(429,'權限或限流'),(403,'權限或限流'),(503,'待重測')]:
            self.assertEqual(m.classify(code),expected)

    @patch('monitor.urlopen')
    def test_fallback(self,request):
        url='https://example.org/'
        request.side_effect=[HTTPError(url,405,'',{},None),HTTPError(url,404,'',{},None)]
        self.assertEqual(m.probe(url)[0],'疑似失效')
        self.assertEqual([i.args[0].method for i in request.call_args_list],['HEAD','GET'])

    @patch('monitor.urlopen',side_effect=TimeoutError())
    def test_timeout(self,request):
        self.assertEqual(m.probe('https://example.org/')[0],'待重測')
