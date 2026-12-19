import json
import unittest
from pathlib import Path
from evidence import chunks, cite, fuse, validate
from run import score


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="r", key="r", committee="C", title="Report", url="https://example.org",
                        text="Section 1. Budget\nThe limit is 15\nmillion dollars.")
        self.hit = next(chunks([self.row]))
        self.case = dict(question="What limit?", source="r", anchor="limit", answers=["15 million"])

    def test_window(self):
        for r in chunks([self.row], 4, 2):
            self.assertEqual(self.row["text"][r["start"]:r["end"]], r["text"])

    def test_quote(self):
        self.assertEqual(cite(self.hit, "15 million")["answer"], "15\nmillion")

    def test_no_invention(self):
        for output in ["", "unknown", "5 million", "fifteen million"]:
            self.assertIsNone(cite(self.hit, output))

    def test_returned_wrong_span(self):
        result = dict(raw="dollars", citation=cite(self.hit, "dollars"))
        flags = score(self.case, [self.hit], result)
        self.assertEqual((flags["answered"], flags["supported_exact"]), (1, 0))

    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            validate([dict(self.case, source="x")], [self.hit])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate([self.case, self.case], [self.hit])

    def test_fusion(self):
        self.assertEqual(fuse([1, 2], [3, 2])[0], 2)

    def test_split(self):
        cases = json.loads(Path("questions.json").read_text())
        self.assertEqual(len(cases), 100)
        self.assertEqual(sum(c["source"] is None for c in cases), 20)

    def test_disagreement(self):
        from evidence import verify
        c = cite(self.hit, "15 million")
        result = dict(raw="15 million", citation=c)
        self.assertEqual(verify(result, [c])["status"], "answer")
        self.assertEqual(verify(result, [None])["status"], "abstain")
        self.assertEqual(verify(result, [dict(c, answer="16 million")])["status"], "abstain")
        other = dict(c, url="https://example.net", answer="16 million")
        self.assertEqual(verify(result, [c, other])["status"], "review")
