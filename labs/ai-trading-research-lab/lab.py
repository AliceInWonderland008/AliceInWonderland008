"""Research only: deterministic synthetic returns; no orders or market inputs."""
from argparse import ArgumentParser
from dataclasses import dataclass
from datetime import date, timedelta
from math import sqrt
from random import Random
from statistics import mean

@dataclass(frozen=True)
class Bar:
    day: date
    ret: float

@dataclass(frozen=True)
class Result:
    name: str
    ending_value: float
    max_drawdown: float
    turnover: float
    equity: tuple[float, ...]
    exposures: tuple[float, ...]

def synthetic_bars(n=360, seed=72):
    """Each return is close-to-close; regimes are simulated, not market forecasts."""
    rng = Random(seed)
    start = date(2020, 1, 1)
    bars = []
    while len(bars) < n:
        if start.weekday() < 5:
            j = len(bars)
            drift, noise = [(0.001, 0.009), (-0.002, 0.018), (0.0005, 0.011)][(j // 60) % 3]
            bars.append(Bar(start, drift + rng.uniform(-noise, noise)))
        start += timedelta(days=1)
    return tuple(bars)

def rms(values):
    return sqrt(mean(x * x for x in values))

def fit_vol_target(training, window=20):
    """Calibrate a frozen per-bar RMS target solely from training observations."""
    if len(training) < window:
        raise ValueError("training too short")
    return mean(rms([b.ret for b in training[i-window:i]])
                for i in range(window, len(training) + 1))

def research_weight(history, target, window=20):
    """Transparent demo: long-only trend gate and volatility cap; no leverage."""
    if len(history) < window:
        return 0.0
    values = [b.ret for b in history[-window:]]
    vol = rms(values)
    if mean(values) <= 0 or vol == 0:
        return 0.0
    return min(1.0, target / vol)

def simulate(bars, start, weight, cost_bps=10.0, name="demo"):
    """Trade at prior close using data no later than the close before it.

    weight is desired risky-asset portfolio fraction, rebalanced each bar.
    Turnover is measured against drifted holdings, costs use pre-trade NAV.
    """
    if not 2 <= start < len(bars):
        raise ValueError("invalid holdout start")
    if not 0 <= cost_bps < 10000:
        raise ValueError("invalid cost")
    if any(bars[i].day <= bars[i-1].day for i in range(1, len(bars))):
        raise ValueError("bars must be strictly ordered")
    if any(not -1 < b.ret for b in bars):
        raise ValueError("invalid simple return")

    cost = cost_bps / 10000
    equity, exposures = [1.0], []
    nav = 1.0
    current = turnover = 0.0
    for i in range(start, len(bars)):
        # Return i begins after close i-1. Latest signal input is close i-2.
        desired = weight(bars[:i-1])
        if not 0 <= desired <= 1:
            raise ValueError("exposure must be between 0 and 1")
        traded = abs(desired - current)
        turnover += traded
        nav *= (1 - traded * cost) * (1 + desired * bars[i].ret)
        current = desired * (1 + bars[i].ret) / (1 + desired * bars[i].ret)
        equity.append(nav)
        exposures.append(desired)
    # Charge liquidation at the last close so both approaches end in cash.
    turnover += current
    nav *= 1 - current * cost
    equity.append(nav)
    peak, drawdown = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        drawdown = max(drawdown, 1 - value / peak)
    return Result(name, nav, drawdown, turnover, tuple(equity), tuple(exposures))

def run(bars, split, cost_bps):
    if split < 22:
        raise ValueError("need 22 or more training bars")
    target = fit_vol_target(bars[:split-1])
    baseline = simulate(bars, split, lambda _: 1.0, cost_bps, "Buy & hold")
    lab = simulate(bars, split, lambda h: research_weight(h, target), cost_bps,
                   "Research demo")
    return target, (baseline, lab)

def main():
    p = ArgumentParser(description="Synthetic, time-ordered research demonstration")
    p.add_argument("--seed", type=int, default=72)
    p.add_argument("--cost-bps", type=float, default=10)
    args = p.parse_args()
    bars = synthetic_bars(seed=args.seed)
    # 239 training bars, one-bar gap at fit boundary, 120 evaluation bars.
    split = 240
    target, results = run(bars, split, args.cost_bps)
    print("AI Trading Research Lab | synthetic data only")
    print(f"Training: {split-1} bars; skipped: 1; holdout: {len(bars)-split} bars")
    print(f"Seed: {args.seed}; transaction cost: {args.cost_bps:g} bps; frozen RMS target: {target:.5f}")
    print(f"{'Model':<16} {'Ending NAV':>12} {'Max DD':>9} {'Turnover':>10}")
    for r in results:
        print(f"{r.name:<16} {r.ending_value:>12.4f} {r.max_drawdown:>8.2%} {r.turnover:>9.2f}x")
    print("Not a forecast, recommendation, or claim about real markets.")

if __name__ == "__main__":
    main()
