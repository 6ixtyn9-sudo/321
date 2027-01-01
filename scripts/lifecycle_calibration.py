"""Seeded calibration for the Phase 0/1 lifecycle operating point.

Reproduces the design document's Block A-D numbers:
  A. closed-form fixed-n power (one-sided 5%, 80% power);
  B. null false-sunset rates under DAILY PEEKING (the sequential
     discipline the margin buys), 500 trials x 200-day horizons;
  C. sequential detection speed for degraded tiers;
  D. paired challenger-vs-incumbent sunrise false-switch rate under
     the null (the reason sunrise stays owner-confirmed).

Basis: the production test compares hit against DEVIGGED implied
probabilities, so the sim legs are generated with hit ~ Bernoulli(
implied) under the null (deviation d = hit - implied, mean 0) —
exactly the corrected basis. Arrivals: fillers ~1.4/day planning
(3/day sensitivity), anchors ~4/day. Decay half-life 90d, DEFF 1.5,
matching lifecycle.py. Exponential-decay weights share a common
factor at any peek day, which cancels in dbar/var/n_eff, so the sim
accumulates fixed base weights b_i = 0.5**(-day_i/90) incrementally.

Monte-Carlo error at 500 trials is rate-dependent (~1.1pp SE on a
7% rate, ~0.8pp on a 3% rate); treat the second digit cautiously.

Run: python3 scripts/lifecycle_calibration.py [--trials N]
"""

from __future__ import annotations

import argparse
import math
import random

SEED = 20260101
HORIZON_DAYS = 200
DEFF = 1.5
HALF_LIFE_DAYS = 90.0
Z_FIRE = -1.645
Z_95_ONE_SIDED = 1.644854
Z_80 = 0.841621


def _poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    threshold = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        p *= rng.random()
        if p <= threshold:
            return k
        k += 1


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def simulate_tier(rng: random.Random, *, arrival: float, implied_mean: float,
                  degradation: float, margin: float, n_min: int) -> int | None:
    """First daily-peek day (1-based) the sunset test fires, or None."""
    sw = sw2 = sd = sd2 = 0.0
    for day in range(HORIZON_DAYS):
        base_weight = 0.5 ** (-day / HALF_LIFE_DAYS)
        for _ in range(_poisson(rng, arrival)):
            implied = _clamp(rng.gauss(implied_mean, 0.06), 0.05, 0.95)
            true_p = _clamp(implied - degradation, 0.01, 0.99)
            hit = 1.0 if rng.random() < true_p else 0.0
            d = hit - implied
            sw += base_weight
            sw2 += base_weight * base_weight
            sd += base_weight * d
            sd2 += base_weight * d * d
        if sw <= 0:
            continue
        n_eff = sw * sw / sw2
        if n_eff < n_min:
            continue
        dbar = sd / sw
        var = max(0.0, sd2 / sw - dbar * dbar)
        se = math.sqrt(var * DEFF / n_eff)
        if se > 0:
            if (dbar + margin) / se < Z_FIRE:
                return day + 1
        elif dbar + margin < 0:
            return day + 1
    return None


def _percentile(sorted_values: list[int], q: float) -> float:
    if not sorted_values:
        return float("nan")
    index = min(len(sorted_values) - 1, int(q * len(sorted_values)))
    return float(sorted_values[index])


def block_b(trials: int) -> None:
    print("Block B — null false-sunset per tier test (200d daily peeking)")
    filler_configs = [(0.0, 60), (0.02, 40), (0.02, 60), (0.02, 100), (0.03, 60), (0.05, 60)]
    for margin, n_min in filler_configs:
        rng = random.Random(SEED)
        fires = sum(
            simulate_tier(rng, arrival=1.4, implied_mean=0.62, degradation=0.0,
                          margin=margin, n_min=n_min) is not None
            for _ in range(trials))
        print(f"  filler margin {margin:.2f} n_min {n_min}: {fires / trials:.1%}")
    for margin in (0.0, 0.02, 0.03):
        rng = random.Random(SEED)
        fires = sum(
            simulate_tier(rng, arrival=4.0, implied_mean=0.78, degradation=0.0,
                          margin=margin, n_min=60) is not None
            for _ in range(trials))
        print(f"  anchor margin {margin:.2f} n_min 60: {fires / trials:.1%}")


def block_c(trials: int) -> None:
    print("Block C — sequential detection (median among detected; P = detected within 200d)")
    cases = [
        ("filler -10pp @1.4/d", 1.4, 0.62, 0.10, 0.02),
        ("filler -10pp @1.4/d", 1.4, 0.62, 0.10, 0.03),
        ("filler -10pp @3/d", 3.0, 0.62, 0.10, 0.02),
        ("filler -15pp @1.4/d", 1.4, 0.62, 0.15, 0.03),
        ("filler -5pp @1.4/d", 1.4, 0.62, 0.05, 0.03),
        ("anchor -10pp @4/d", 4.0, 0.78, 0.10, 0.02),
        ("anchor -10pp @4/d", 4.0, 0.78, 0.10, 0.03),
        ("anchor -5pp @4/d", 4.0, 0.78, 0.05, 0.03),
    ]
    for label, arrival, mean, degradation, margin in cases:
        rng = random.Random(SEED)
        days = []
        for _ in range(trials):
            fired = simulate_tier(rng, arrival=arrival, implied_mean=mean,
                                  degradation=degradation, margin=margin, n_min=60)
            if fired is not None:
                days.append(fired)
        days.sort()
        print(f"  {label} margin {margin:.2f}: median {_percentile(days, 0.50):.0f}d "
              f"p75 {_percentile(days, 0.75):.0f}d p90 {_percentile(days, 0.90):.0f}d "
              f"P(<=200d) {len(days) / trials:.1%}")


def block_d(trials: int) -> None:
    print("Block D — paired sunrise false-switch under the null (core tests only)")
    win_prob = 0.30
    win_units = 1.0 / win_prob - 1.0
    for paired_days in (30, 60):
        rng = random.Random(SEED)
        switches = 0
        for _ in range(trials):
            diffs = []
            for _day in range(paired_days):
                day_diff = 0.0
                for sign in (1.0, -1.0):  # challenger minus incumbent
                    units = 0.0
                    for _ticket in range(_poisson(rng, 0.8)):
                        units += win_units if rng.random() < win_prob else -1.0
                    day_diff += sign * units
                diffs.append(day_diff)
            mean = sum(diffs) / paired_days
            var = sum((d - mean) ** 2 for d in diffs) / max(1, paired_days - 1)
            se = math.sqrt(var / paired_days)
            if mean > 0.10 and se > 0 and mean / se > 1.96:
                switches += 1
        print(f"  paired_days {paired_days}: false-switch {switches / trials:.1%}")


def block_a() -> None:
    print("Block A — closed-form fixed-n power (one-sided 5%, 80% power)")
    factor = (Z_95_ONE_SIDED + Z_80) ** 2
    for label, p in (("filler (p=0.50)", 0.50), ("anchor (p=0.75)", 0.75)):
        for delta in (0.05, 0.10, 0.15):
            n = math.ceil(factor * p * (1 - p) / delta ** 2)
            print(f"  {label} detect {delta:.0%}: n={n} raw, n={math.ceil(n * DEFF)} at DEFF {DEFF:g}")
    var_sum = 0.30 * 0.70 + 0.40 * 0.60
    n_arm = math.ceil(factor * var_sum / 0.10 ** 2)
    print(f"  ticket-level 0.30 vs 0.40: n={n_arm} per arm raw, "
          f"n={math.ceil(n_arm * DEFF)} at DEFF {DEFF:g}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=500)
    args = parser.parse_args()
    block_a()
    block_b(args.trials)
    block_c(args.trials)
    block_d(args.trials)


if __name__ == "__main__":
    main()
