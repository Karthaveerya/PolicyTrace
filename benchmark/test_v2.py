import unittest,json
from unittest.mock import patch,MagicMock
from pathlib import Path
from pipeline import Search,generate
from evaluate import score

class Checks(unittest.TestCase):
    def setUp(self):
        self.s=Search('headings')
        self.q='What did Debroy say about railway regulation?'
        self.a=self.s.ask(self.q)

    def test_corpus(self):
        cases=json.loads(Path('cases.json').read_text())
        ids={r['id'] for r in self.s.rows}
        self.assertEqual(len(ids),20)
        self.assertEqual(len(set(c['question'] for c in cases)),100)
        for case in cases:
            self.assertTrue(set(case['gold'])<=ids)
    def test_evidence(self):
        e=self.a['evidence'][0]
        self.assertIn('Debroy',e['committee'])
        self.assertEqual(e['quote'],Path('reports/Debroy.md').read_text().splitlines()[2])
        self.assertIn('118629',e['source'])
    def test_missing(self):
        for q in ['','Who proposed lunar exploration?']:
            self.assertEqual(self.s.ask(q)['status'],'abstain')
    def test_multiple(self):
        self.assertEqual(self.s.ask('Which committees discussed railway budget and grain quality?')['status'],'review')
    def test_false_attribution(self):
        r=score({'gold':['x']},{'evidence':[{'id':'y'}],'retrieved':['x','y']},{'x':'A','y':'B'})
        self.assertEqual((r['wrong_committee'],r['missed'],r['all_at_5']),(1,0,1))
    def test_miss_not_wrong(self):
        r=score({'gold':['x']},{'evidence':[],'retrieved':[]},{'x':'A'})
        self.assertEqual((r['wrong_committee'],r['missed']),(0,1))
    def test_no_generation_on_abstention(self):
        self.assertEqual(generate('q',{'status':'abstain'},'fake')['status'],'skipped')
    @patch('pipeline.urllib.request.urlopen')
    def test_mocked_citation_validation(self,opener):
        e=self.a['evidence'][0]
        for cite,quote,expected in [(e['id'],e['quote'],'cited'),('bogus',e['quote'],'invalid'),(e['id'],'fabricated','invalid')]:
            raw=json.dumps(dict(answer='Example',citation=cite,quote=quote))
            opener.return_value.__enter__.return_value.read.return_value=json.dumps(dict(response=raw))
            self.assertEqual(generate(self.q,self.a,'fake')['status'],expected)
