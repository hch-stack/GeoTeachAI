"""Regression checks for the shared, script-free teacher/AI guide."""
from pathlib import Path
import unittest
from collections import Counter
from teaching_guide import load, digest, SITE


class TeachingGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guide = load('guide/topics.json')
        cls.terms = {t['term']: t for t in cls.guide['terms']}
        cls.quality = load('guide/quality.json')

    def test_discovery(self):
        self.assertIn(SITE+'guide/topics.html', Path('index.html').read_bytes()[:4096].decode('utf-8','ignore'))
        self.assertIn('guide/topics.json', Path('START.md').read_text())
        self.assertIn('guide/quality.json', Path('api/guide.json').read_text())
        self.assertEqual(self.quality['cards'].keys(), load('answers/cards.json').keys())

    def test_shared_vocabulary(self):
        for entry in load('concepts.json'):
            term = self.terms[entry['term']]
            for k, v in entry.items():
                self.assertEqual(v, term[k])
            self.assertEqual(set(term['cards']), set(term['resources']))
            for url in term['resources'].values():
                self.assertTrue(url.startswith(SITE) and Path(url[len(SITE):]).is_file(), url)
            for layer in term['layers']:
                url = self.guide['layers'][layer]['url']
                self.assertTrue(Path(url[len(SITE):]).is_file(), url)
            for code in term['lessons']:
                self.assertTrue(set(term['cards']).intersection(self.guide['lessons'][code]['cards']))
        self.assertEqual(len(self.guide['lessons']),len(load('api/lessons.json')['items']))
        self.assertTrue({'C39','TWA2025','TWA2018'} <= set(self.terms['少子化']['cards']))
        self.assertTrue({'G-NT14','G-NT15'} <= set(self.terms['外籍移工']['cards']))
        for word in ('半導體','糧食自給率'):
            self.assertTrue(self.terms[word]['links'])
            self.assertFalse(self.terms[word]['cards'])

    def test_scope(self):
        q = self.quality
        self.assertEqual(Counter(q['cards'].values()), q['counts'])
        for k,c in load('api/cards.json').items():
            if c['access']=='source':
                self.assertEqual(q['cards'][k],'D')
            if c['access']=='live':
                self.assertEqual(q['cards'][k],'E')
        for k, grade in q['cards'].items():
            self.assertEqual(grade == 'B', k in q['evidence'])
        self.assertTrue(load('api/verified.json').keys() <= q['evidence'].keys())
        for k, proof in q['evidence'].items():
            if 'version' in proof:
                self.assertEqual(proof['date'], load('guide/wdi-check.json')['checked_at'][:10])
                self.assertEqual(load('guide/wdi-snapshots.json')[k][0],digest('samples/'+k+'.csv'))
        for check in load('guide/checks.json'):
            self.assertEqual(check['local_sha256'],digest(check['file']))
            self.assertEqual(check['differences'],0)
            self.assertTrue(check['scope'])
        self.assertNotIn('160487',q['evidence'])
        self.assertIn('1 公斤',q['evidence']['FARM601C']['scope'])

    def test_station_names(self):
        names = load('place-names.json')
        sites = {k:region for k,group,region,*_ in load('find-core.json')['rows']
                 if group in ('climate','baseline')}
        self.assertTrue(names['stations'].keys() <= sites.keys())
        self.assertTrue(set(sites.values()) <= names['regions'].keys())
        self.assertEqual(names['stations']['TN-JA000047662'],'東京')
