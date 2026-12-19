import unittest

from comparison import report, ratio
from run import evaluate


class AttributionTest(unittest.TestCase):
    def test_empty_denominator(self):
        self.assertEqual(ratio(0, 0), "n/a")

    def test_stages(self):
        rows = [dict(id=k, key=k, committee=k, text="deadline 30 days") for k in "AB"]
        cases = [dict(question="deadline?", source="A", anchor="deadline", answers=["30 days"]),
                 dict(question="cost?", source=None, anchor="", answers=[])]
        rankings = {"naive": [[1, 0], [0]], "hybrid": [[0, 1], [0]]}
        outputs, spans = {}, {}
        for i in range(2):
            citation = dict(answer="30 days", url=rows[i]["key"])
            outputs["deadline?", i] = dict(raw="30 days", citation=citation)
            spans["deadline?", i] = citation
        outputs["cost?", 0] = dict(raw="unknown", citation=None)
        spans["cost?", 0] = None
        stats, _ = evaluate(rows, cases, rankings, outputs, spans, {"A": "A"})
        self.assertEqual(stats["naive"]["verified_wrong_committee"], 1)
        self.assertEqual(stats["naive"]["top5_support"], 1)
        self.assertEqual(stats["hybrid"]["verified_correct"], 1)
        self.assertEqual(stats["hybrid"]["verified_abstain"], 1)
        self.assertIn("1/1 (100.0%)", report(stats))

        # A missing reader span must reduce coverage even for a correct quote.
        spans["deadline?", 0] = None
        stats, _ = evaluate(rows, cases, rankings, outputs, spans, {"A": "A"})
        self.assertEqual(stats["hybrid"]["answered"], 1)
        self.assertEqual(stats["hybrid"]["verified_answered"], 0)
        self.assertIn("n/a", report(stats))
