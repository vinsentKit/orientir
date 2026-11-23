import json
import unittest
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orientir import WEIGHTS, evaluate, load_json, rank  # noqa: E402


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.applicant = load_json(ROOT / "data" / "applicant_example.json")
        self.directions = load_json(ROOT / "data" / "directions.json")

    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0)

    def test_missing_exam_excludes_direction(self):
        business = next(item for item in self.directions if item["code"] == "38.03.05")
        result = evaluate(self.applicant, business)
        self.assertTrue(result["excluded"])
        self.assertTrue(any("обществознание" in reason for reason in result["reasons"]))

    def test_demo_ranking_leader(self):
        accepted, excluded = rank(self.applicant, self.directions)
        self.assertEqual(accepted[0]["code"], "09.03.03")
        self.assertGreater(accepted[0]["score"], accepted[1]["score"])
        self.assertTrue(any(item["code"] == "38.03.05" for item in excluded))

    def test_score_is_weighted_sum(self):
        direction = next(item for item in self.directions if item["code"] == "09.03.03")
        result = evaluate(self.applicant, direction)
        manual = sum(result["weighted"].values()) * 100
        self.assertAlmostEqual(result["score"], round(manual, 2))

    def test_cards_are_unique(self):
        codes = [item["code"] for item in self.directions]
        self.assertEqual(len(codes), len(set(codes)))
        json.dumps(self.directions, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
