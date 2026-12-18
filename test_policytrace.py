import json
import tempfile
import unittest
from pathlib import Path
from policytrace import Index, evaluate, passages


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.index = Index("reports")

    def test_heading_context(self):
        result = self.index.ask("What did Delta recommend for flood warnings?")
        self.assertEqual(result["status"], "answer")
        self.assertEqual(result["evidence"][0]["section"], ["Delta Committee", "Flood warnings"])
        self.assertIn("delta.md:L3-L3", result["answer"])

    def test_multiple_sources(self):
        result = self.index.ask("reservoir alerts")
        self.assertEqual(result["status"], "review")
        self.assertEqual(len(result["evidence"]), 2)
        self.assertIn("six hours", result["answer"])
        self.assertIn("two hours", result["answer"])

    def test_missing(self):
        for query in ["", "What?", "aviation taxes", "River airport funding"]:
            self.assertEqual(self.index.ask(query)["status"], "abstain")

    def test_line_ranges(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "a.md"
            file.write_text("# East\n## Water\n### Tests\nOne\nTwo\n## Roads\nThree")
            a, b = passages(folder)
            self.assertEqual(a["quote"], "One\nTwo")
            self.assertEqual(a["id"], "a.md:L4-L5")
            self.assertEqual(b["section"], ["East", "Roads"])

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                Index(folder)
            (Path(folder) / "bad.md").write_text("No source")
            with self.assertRaises(ValueError):
                Index(folder)

    def test_separate_metrics(self):
        cases = json.loads(Path("cases.json").read_text())
        metrics = evaluate(self.index, cases)
        self.assertEqual(metrics["cases"], len(cases))
        self.assertEqual(metrics["correct_abstentions"], 2)
        self.assertEqual(metrics["unsupported_citations"], 0)
        self.assertEqual(metrics["all_gold_at_5"], 6)
