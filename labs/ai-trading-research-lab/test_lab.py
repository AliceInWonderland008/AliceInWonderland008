from datetime import date, timedelta
from dataclasses import replace
import unittest

from lab import Bar, synthetic_bars, simulate, fit_vol_target, research_weight, run

class LabTests(unittest.TestCase):
    def test_synthetic_data_deterministic_and_ordered(self):
        bars = synthetic_bars()
        self.assertEqual(bars, synthetic_bars())
        self.assertNotEqual(bars, synthetic_bars(seed=73))
        self.assertTrue(all(b.day.weekday() < 5 for b in bars))
        self.assertTrue(all(a.day < b.day for a, b in zip(bars, bars[1:])))

    def test_signal_never_sees_execution_close_or_later(self):
        bars = synthetic_bars(65)
        changed = bars[:35] + (replace(bars[35], ret=-0.9),) + bars[36:]
        prior = simulate(bars, 30, lambda h: float(h[-1].ret > 0))
        later = simulate(changed, 30, lambda h: float(h[-1].ret > 0))
        self.assertEqual(prior.exposures[:7], later.exposures[:7])
        self.assertEqual(prior.equity[:6], later.equity[:6])

    def test_training_not_affected_by_holdout(self):
        bars = synthetic_bars()
        changed = bars[:240] + tuple(replace(b, ret=0.5) for b in bars[240:])
        self.assertEqual(run(bars, 240, 10)[0], run(changed, 240, 10)[0])

    def test_buy_hold_cost_and_drawdown(self):
        d = date(2020, 1, 1)
        bars = tuple(Bar(d + timedelta(days=i), r)
                     for i, r in enumerate((0, 0, -0.1, 0.0)))
        r = simulate(bars, 2, lambda _: 1.0, 10)
        self.assertAlmostEqual(r.ending_value, 0.999 * 0.9 * 0.999)
        self.assertAlmostEqual(r.turnover, 2)
        self.assertAlmostEqual(r.max_drawdown, 1 - r.ending_value)

    def test_risk_weight_and_rebalance(self):
        bars = synthetic_bars()
        t = fit_vol_target(bars[:239])
        result = run(bars, 240, 10)[1][1]
        self.assertTrue(all(0 <= w <= 1 for w in result.exposures))
        future = tuple(replace(b, ret=0.50) for b in bars[:25])
        self.assertAlmostEqual(research_weight(future, 0.01), 0.02)
        self.assertEqual(research_weight(tuple(replace(b, ret=-0.01) for b in future), t), 0.0)

if __name__ == "__main__":
    unittest.main()
