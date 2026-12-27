# AI Trading Research Lab

**AI-native founder's experiment in reproducible, risk-aware research.** A compact Python sandbox for evaluating a proposed portfolio rule against a baseline before trusting it. It requires no broker, account, market feed, API key, or external dependency. This example uses a transparent rule-based research control, not a trained AI model. Developed with AI assistance and independently tested.

## Run

Python 3.9+; from the project directory:

```bash
python lab.py
python -m unittest -v
python lab.py --seed 73 --cost-bps 25
```

## Experiment design

1. Generate 360 weekday observations of fictional close-to-close returns using a fixed seed and three constructed regimes.
2. Freeze the rolling RMS volatility target on the first 239 observations; leave one bar out of fitting for the initial execution boundary. Evaluate both approaches on the final 120 observations, without fitting or selecting on the holdout.
3. Compare a 100% synthetic risky-asset baseline with a long-only trend gate and volatility cap: use cash if trailing mean return is nonpositive, otherwise allocate the smaller of 1 and target/trailing RMS. No leverage or short selling.
4. For return i, the latest signal input is close i−2; a simulated trade at close i−1 is subjected to return i. This lag avoids using the execution close to form the signal.
5. Start both portfolios at unit NAV in cash. Costs are approximated as basis points times the change from drifted risky allocation, applied to pre-trade NAV. Initial entry and terminal liquidation both incur fees. Cash earns zero.
6. Report final normalized NAV, maximum drawdown (including initial NAV and exit fee), and total turnover.

## Reproducible sample

```text
AI Trading Research Lab | synthetic data only
Training: 239 bars; skipped: 1; holdout: 120 bars
Seed: 72; transaction cost: 10 bps; frozen RMS target: 0.00704
Model              Ending NAV    Max DD   Turnover
Buy & hold             0.9772   14.46%      2.00x
Research demo          1.0183    7.58%     13.03x
Not a forecast, recommendation, or claim about real markets.
```

Change the synthetic seed and cost and the outcome can reverse:

```text
Seed: 73; transaction cost: 25 bps; frozen RMS target: 0.00672
Model              Ending NAV    Max DD   Turnover
Buy & hold             0.9459    8.61%      2.00x
Research demo          0.9062    9.59%     16.03x
```

The deliberately artificial comparison proves only that the accounting and testing entry point runs. The less favorable alternative illustrates why one should not infer a market edge from a selected simulation. A next step is rolling walk-forward evaluation across untouched scenarios with an independent review of execution assumptions.

## Verification and limitations

Five unit tests check deterministic dates/returns, look-ahead isolation by perturbing a future return, out-of-sample fit isolation, hand-computed cost/drawdown accounting, and exposure constraints. All five tests pass in Python. The model omits market impact, liquidity, funding, taxes, holidays, cash interest, and live execution; it is not suitable for placing trades.

No real assets, personal positions, proprietary strategies, orders, credentials or brokerage connection are included. Synthetic educational demonstration, not financial advice or evidence of investment performance.
