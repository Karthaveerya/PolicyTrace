import unittest

from review import method_options


class MethodMenuTests(unittest.TestCase):
    def test_senate_pilot(self):
        runs = [
            {"mode": mode, "decision": {"status": "answer"}}
            for mode in ["naive", "naive", "hybrid"]
        ]
        menu = method_options(runs)
        self.assertEqual(menu.count("<option"), 2)
        self.assertLess(menu.index('value="hybrid"'), menu.index('value="naive"'))
        self.assertNotIn('value="body"', menu)

    def test_retrieval_only_methods_have_no_answers_to_inspect(self):
        runs = [
            {"mode": "dense", "decision": None},
            {"mode": "body", "decision": {"status": "abstain"}},
        ]
        self.assertEqual(
            method_options(runs),
            '<option value="body">BM25 on passage text</option>',
        )
