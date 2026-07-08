import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest

from app.mock_data import ALL_SCENARIOS
from app.fusion import run_scenario, softmax, CONFIRMED


class TestSoftmax(unittest.TestCase):
    def test_softmax_sums_to_one(self):
        scores = {"a": 2.0, "b": 5.0, "c": 1.0}
        result = softmax(scores)
        self.assertAlmostEqual(sum(result.values()), 1.0, places=6)

    def test_softmax_highest_score_wins(self):
        scores = {"a": 1.0, "b": 9.0}
        result = softmax(scores)
        self.assertGreater(result["b"], result["a"])

    def test_softmax_empty(self):
        self.assertEqual(softmax({}), {})


class TestScenarios(unittest.TestCase):
    """Each scenario should converge to CONFIRMED on the correct participant."""

    EXPECTED_CANDIDATE = {
        "device_name_join": "p2",
        "nickname_join": "p2",
        "wrong_calendar_name": "p2",
        "multiple_interviewers": "p3",
        "rename_mid_call": "p2",
        "silent_observers": "p2",
    }

    def test_all_scenarios_identify_correct_candidate(self):
        for name, scenario in ALL_SCENARIOS.items():
            results = run_scenario(scenario)
            final = results[-1]
            expected = self.EXPECTED_CANDIDATE[name]
            self.assertEqual(
                final.top_participant, expected,
                f"Scenario '{name}' picked {final.top_participant}, expected {expected}"
            )

    def test_all_scenarios_reach_confirmed_state(self):
        for name, scenario in ALL_SCENARIOS.items():
            results = run_scenario(scenario)
            final = results[-1]
            self.assertEqual(
                final.state, CONFIRMED,
                f"Scenario '{name}' ended in state {final.state}, expected CONFIRMED"
            )

    def test_confidence_always_valid_distribution(self):
        for name, scenario in ALL_SCENARIOS.items():
            results = run_scenario(scenario)
            for r in results:
                total = sum(r.confidence.values())
                self.assertAlmostEqual(total, 1.0, places=5,
                                        msg=f"Scenario '{name}' at t={r.timestamp} confidence doesn't sum to 1")


if __name__ == "__main__":
    unittest.main()
