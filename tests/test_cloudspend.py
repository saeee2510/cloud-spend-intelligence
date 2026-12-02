import unittest

import pandas as pd

from cloudspend import anomaly, forecast, generate, insights, optimize


class CloudSpend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.daily = generate.daily_costs()
        cls.flagged = anomaly.detect(cls.daily)

    def test_detector_catches_injected_anomalies_with_few_false_alarms(self):
        ev = anomaly.evaluate(self.flagged)
        self.assertGreaterEqual(ev["recall"], 0.9)
        self.assertGreaterEqual(ev["precision"], 0.8)

    def test_detector_uses_no_future_data(self):
        d = self.daily.copy()
        cutoff = pd.Timestamp("2026-01-01")
        d.loc[d.date > cutoff, "cost"] *= 10
        before = anomaly.detect(self.daily)
        after = anomaly.detect(d)
        mask_b = before.date <= cutoff
        mask_a = after.date <= cutoff
        self.assertTrue((before[mask_b].flagged.values == after[mask_a].flagged.values).all())

    def test_forecast_beats_naive_benchmark(self):
        total = self.daily.groupby("date").cost.sum()
        bt = forecast.backtest(total, pd.date_range("2025-07-31", "2026-09-30", freq="ME"))
        self.assertLess(bt.model_ape.mean(), bt.naive_ape.mean())

    def test_one_recommendation_per_resource(self):
        recs = optimize.recommend(generate.resources())
        self.assertEqual(recs.resource_id.nunique(), len(recs))
        self.assertTrue((recs.est_monthly_savings <= recs.monthly_cost).all())

    def test_idle_rule_takes_priority(self):
        r = pd.DataFrame([{"resource_id": "x", "team": "web", "kind": "vm", "monthly_cost": 100.0,
                           "avg_utilization": 0.01, "days_idle": 30, "days_since_access": 0}])
        self.assertEqual(optimize.recommend(r).action.iloc[0], "Shut down idle resource")

    def test_template_summary_is_fully_grounded(self):
        recs = optimize.recommend(generate.resources())
        f = insights.facts_for(pd.Period("2026-10", "M"), self.daily, self.flagged, 123456.0, recs)
        self.assertEqual(insights.ungrounded_numbers(insights.template_summary(f), f), [])

    def test_grounding_check_catches_invented_numbers(self):
        f = {"month": "2026-10", "total_spend": 1000}
        self.assertEqual(insights.ungrounded_numbers("Spend was $1,000, up 12%.", f), ["12"])


if __name__ == "__main__":
    unittest.main()
