import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
import alternatives42, check_age42, check_power, audit42
from teaching_guide import SITE, load


class Evidence(unittest.TestCase):
    def test_year_and_hash_binding(self):
        p=load('guide/age42.json')
        self.assertEqual(len(list(check_age42.reviewed(p))),8)
        p['records']['AGE2021']['hashes'].reverse()
        self.assertNotIn('AGE2021',list(check_age42.reviewed(p)))
        p=load('guide/power42.json')
        cards=load('api/cards.json')
        self.assertEqual(len(list(check_power.reviewed(p,cards))),56)
        p['records']['CL01']['inputs'][0]['url']='changed'
        self.assertNotIn('CL01',list(check_power.reviewed(p,cards)))
        p['records']['CL02']['hashes'][1]='changed'
        self.assertNotIn('CL02',list(check_power.reviewed(p,cards)))

    def test_reject_wrong_climate(self):
        url=load('api/cards.json')['CL01']['links'][0]
        rows=load('api/CL01.json')[:12]
        fixture={'geometry':{'coordinates':[138.99,37.92]},'header':{'fill_value':-999,'range':'(January 2001 - December 2025)','time_standard':'LST'},
            'parameters':{'PRECTOTCORR':{'units':'mm/day'},'T2M':{'units':'C'}},
            'properties':{'parameter':{k:{month:float(row[j]) for month,row in zip(check_power.MONTHS,rows)} for k,j in [('T2M',4),('PRECTOTCORR',5)]}}}
        def run(d):
            return check_power.verify(json.dumps(d).encode(),url,rows)
        self.assertEqual(run(fixture)['checks'],24)
        for key,val in [('range','(January 2000 - December 2024)'),('time_standard','UTC'),('fill_value',float(rows[0][4]))]:
            f=copy.deepcopy(fixture)
            f['header'][key]=val
            with self.assertRaises(ValueError):
                run(f)
        fixture['parameters']['PRECTOTCORR']['units']='mm/month'
        with self.assertRaises(ValueError):
            run(fixture)

    def test_monitor_failure_isolated(self):
        with patch('check_age42.audit',side_effect=TimeoutError()),patch('farm42.verify',return_value=None),patch('monitor44.audit',return_value=[]):
            self.assertEqual([v[0] for v in audit42.scheduled('taiwan')],['待複核','一致'])
        with patch('check_power.audit',return_value={'records':{},'pending':{}}):
            self.assertEqual(audit42.scheduled('data')[0][0],'待複核')


class Routes42(unittest.TestCase):
    def test_links(self):
        rules=load('shelf/alternatives.json')['items']
        self.assertEqual(rules,alternatives42.rules())
        self.assertEqual(len({r['id'] for r in rules}),len(rules))
        s=Path('shelf/alternatives.txt').read_text()
        for r in rules:
            self.assertTrue(r['limit'] and r['use'] and r['url'] in s)
            for k in ['url','svg','bw'] if 'svg' in r else ['url']:
                self.assertTrue(r[k].startswith(SITE))
                u=urlsplit(r[k][len(SITE):])
                self.assertTrue(Path(u.path).is_file(),u.path)
                if u.fragment:
                    self.assertIn('id="'+u.fragment+'"',Path(u.path).read_text())
            for key in r['cards']:
                options=load('shelf/item/'+key+'.json')['recommend']['options']
                self.assertTrue(any(v['url']==r['url'] and v['limit']==r['limit'] for v in options))
        for file in ['index.html','shelf/routes.txt','shelf/start.txt']:
            self.assertIn('shelf/alternatives.txt',Path(file).read_text()[:1800])
        self.assertIn('結實面積',s)
        self.assertIn('缺值當零',s)

    def test_outline_has_no_answers(self):
        import xml.etree.ElementTree as ET
        for name in ('outline','outline-bw'):
            root=ET.parse('boundary42/'+name+'.svg')
            self.assertEqual(len(root.findall('.//{*}path')),34)
            labels=[n.text for n in root.findall('.//{*}text')]
            self.assertFalse(any(t.isdecimal() for t in labels))
            self.assertIn('CC BY 3.0 IGO',' '.join(labels))
            self.assertNotIn('Hà Nội',' '.join(labels))
        pine=next(x for x in alternatives42.rules() if x['id']=='pineapple')
        self.assertEqual(len(pine['figures']),5)
        for row in pine['figures']:
            for field in ['svg','bw']:
                self.assertTrue(Path(row[field].removeprefix(SITE)).is_file())
