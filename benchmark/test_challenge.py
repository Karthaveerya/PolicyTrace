import json
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from challenge import audit, render, validate
from pipeline import Search


class ChallengeTests(unittest.TestCase):
    def test_partition(self):
        cases = json.loads(Path("challenge.json").read_text())
        self.assertEqual(len(cases), 100)
        self.assertEqual(sum(not case["gold"] for case in cases), 20)
        validate(cases, Search("body").rows)
        with self.assertRaises(ValueError):
            validate(cases + cases, Search("body").rows)

    def test_abstention(self):
        self.assertEqual(render({"evidence": []}), "Insufficient evidence.")

    def test_rank_and_answer_are_separate(self):
        case = {"question": "railway budget", "gold": ["Debroy.md:L12-L12"]}
        result = audit("headings", [case])
        self.assertEqual(result["totals"]["top1_hit"], 1)
        self.assertIn("[Debroy.md:L12-L12]", result["rows"][0]["output"]["answer"])

    def test_rerank_orders_fused_candidates(self):
        from unittest.mock import MagicMock
        models = MagicMock()
        models.SentenceTransformer.return_value.encode.side_effect = [
            np.eye(20), np.eye(20)[4]]
        predict = models.CrossEncoder.return_value.predict
        predict.return_value = np.arange(12)
        with patch.dict("sys.modules", {"sentence_transformers": models}):
            search = Search("rerank")
            ranking = search.rank("railway budget")
        pairs = predict.call_args.args[0]
        self.assertEqual(len(pairs), 12)
        self.assertIn(search.base.docs[4], [doc for _, doc in pairs])
        self.assertEqual(search.base.docs[ranking[0]], pairs[-1][1])
