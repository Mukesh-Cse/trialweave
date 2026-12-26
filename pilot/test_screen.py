import unittest
from screen import Report, evaluate, predict, ranker, features


def report(title, abstract=""):
    return Report(title, abstract, frozenset())


class PilotTests(unittest.TestCase):
    def test_masking(self):
        self.assertEqual(features(report("NCT01206062 trial")), {})
        self.assertIsNone(predict(report("SPRINT and ACCORD")))

    def test_abstentions_count_as_misses(self):
        cases = {"a": ("SPRINT", report("SPRINT")), "b": ("SPRINT", report("No match"))}
        result = evaluate(cases, predict)
        self.assertEqual(result["fn"], 1)
        self.assertIsNone(result["precision"])

    def test_ambiguous_reports(self):
        assign = ranker({"SPRINT": [report("SPRINT")], "ACCORD": [report("ACCORD")]})
        self.assertIsNone(assign(report("SPRINT and ACCORD")))
        self.assertIsNone(assign(report("unrelated")))
        self.assertEqual(assign(report("SPRINT")), "SPRINT")


if __name__ == "__main__":
    unittest.main()
