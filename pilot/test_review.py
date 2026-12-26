import unittest
from score_review import score


class ReviewScoring(unittest.TestCase):
    def test_matched_time_and_errors(self):
        rows = [dict(batch="A", pmid=str(i), condition=condition, seconds="60",
                     reference=study, decision=study if condition == "manual" else "one")
                for condition in ("manual", "assisted") for i, study in enumerate(("one", "two"))]
        result = score(rows)[0]
        self.assertEqual(result["assisted"]["false_links"], 1)
        self.assertEqual(result["manual"]["minutes_per_100"], 100)
        with self.assertRaises(ValueError):
            score(rows[:-1])
