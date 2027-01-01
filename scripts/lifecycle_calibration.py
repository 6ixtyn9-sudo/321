#!/usr/bin/env python3
"""Calibration for the 321 auto-sunset / auto-sunrise lifecycle design (2027-01-01).

Produces every statistical number quoted in the design document:

  Block A  closed-form classical power + Wilson half-widths (no simulation)
  Block B  NULL false-sunset rates of the tier test (simulated, 200-day horizon
           of daily peeks, sequential)
  Block C  time-to-detect for degraded tiers (simulated)
  Block D  false-switch rates of the paired challenger-vs-incumbent sunrise test

BASIS (red-team correction, pinned): the tier test compares a tier's settled
hit rate with its book-implied rate on a DEVIGGED basis. Derived
double-chance prices are margin-free by construction; direct moneyline
prices are devigged against every captured side of their market (stamped
as ``implied_devig`` going forward). Legacy direct legs with no captured
counterpart are excluded from the test population in production, not
pooled — so this simulator models the TESTED population only: under the
null, hit ~ devigged implied exactly, and a healthy tier's mean deviation
is 0 on both leg bases. Simulating a vig-in basis would shift the null
toward firing by roughly half the vig per direct leg and is wrong.

Production statistic, simulated exactly as specified in the design doc:

  - daily arrivals: fillers ~ choice([0,1,1,2,3]) (mean 1.4/day),
                    anchors ~ choice([2,3,4,5,6]) (mean 4/day)
                    (planning rates; the 2027-01-01 pace ran ~3 fillers/day,
                     covered by the @3/day sensitivity case — detection
                     times scale as 1/arrival rate)
  - implied prob:  fillers ~ U(0.40, 0.65), anchors ~ U(0.65, 0.85)
  - true hit prob: clip(implied + delta, 0.02, 0.98)
  - evidence decay: weights w = 0.5 ** (age_days / 90)
  - weighted mean dev:        dbar = sum(w * d) / sum(w),  d = hit - implied
  - weighted within var:     var  = sum(w * (d - dbar)^2) / sum(w)
  - effective n:             n_eff = (sum w)^2 / sum(w^2)
  - clustered SE:            se = sqrt(var * DEFF / n_eff),  DEFF = 1.5
  - SUNSET FIRES IF:  n_eff >= N_MIN  and  (dbar + MARGIN) / se < -1.645

Monte-Carlo error at 500 trials is rate-dependent: about +/-0.8pp at a 3%
rate and +/-1.1pp at a 7% rate — quote the right bar for the rate read.

Usage: python3 lifecycle_calibration.py [--trials N] [--seed S]
Writes a plain-text report to stdout. Deterministic given --seed.
"""

from __future__ import annotations

import argparse
import math
from statistics import NormalDist

ND = NormalDist()
Z_SUNSET = -1.645  # one-sided 95% quantile
Z_ALPHA = 1.645  # one-sided alpha = 0.05
Z_BETA = 0.8416  # power = 80%
DEFF = 1.5
HALF_LIFE = 90.0
HORIZON = 200

FILLER_ARRIVAL = [0, 1, 1, 2, 3]
FILLER_IMP = (0.40, 0.65)
ANCHOR_ARRIVAL = [2, 3, 4, 5, 6]
ANCHOR_IMP = (0.65, 0.85)


# ---------------------------------------------------------------- block A ---
def wilson_half_width(p: float, n: int, z: float = 1.96) -> float:
    den = 1.0 + z * z / n
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return half


def classical_one_arm_n(delta_pp: float, p_bar: float) -> int:
    sigma2 = p_bar * (1 - p_bar)
    return math.ceil((Z_ALPHA + Z_BETA) ** 2 * sigma2 / (delta_pp / 100.0) ** 2)


def classical_two_prop_n(p1: float, p2: float) -> int:
    num = (Z_ALPHA + Z_BETA) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2))
    return math.ceil(num / (p1 - p2) ** 2)


def block_a() -> None:
    print("=" * 78)
    print("BLOCK A - closed-form power and Wilson half-widths (one-sided 5%, 80% power)")
    print("=" * 78)
    print("One-arm tier test (detect tier deviating delta below book-implied):")
    print(
        f"{'delta':>6s} | {'filler n raw':>12s} {'x DEFF1.5':>10s} {'days@1.4/d':>10s}"
        f" | {'anchor n raw':>13s} {'x DEFF1.5':>10s} {'days@4/d':>9s}"
    )
    for dpp in (5, 10, 15):
        nf = classical_one_arm_n(dpp, 0.52)
        na = classical_one_arm_n(dpp, 0.75)
        print(
            f"{dpp:>5d}pp | {nf:>12d} {math.ceil(nf * DEFF):>10d} {math.ceil(nf * DEFF) / 1.4:>10.0f}"
            f" | {na:>13d} {math.ceil(na * DEFF):>10d} {math.ceil(na * DEFF) / 4.0:>9.0f}"
        )
    print()
    print("Two-proportion ticket-level comparison (p1=0.30 vs p2=0.40, per arm):")
    n2 = classical_two_prop_n(0.30, 0.40)
    print(f"  n/arm raw = {n2}, x DEFF1.5 = {math.ceil(n2 * DEFF)}")
    print(f"  at 0.8 tickets/day/arm -> {math.ceil(n2 * DEFF) / 0.8:.0f} days/arm")
    print()
    print("Wilson 95% half-widths:")
    for p, n in (
        (0.28, 10),
        (0.28, 24),
        (0.30, 40),
        (0.30, 60),
        (0.30, 100),
        (0.30, 200),
        (0.30, 400),
    ):
        print(f"  p={p:.2f} n={n:>3d}: +/-{wilson_half_width(p, n) * 100:.1f}pp")
    print()


# ------------------------------------------------------------- simulation ---
def run_tier_trial(
    delta_pp: float,
    margin_pp: float,
    n_min: int,
    arrival: list[int],
    imp_lo: float,
    imp_hi: float,
    rng,
) -> int | None:
    """One simulated rule-era. Returns the day the tier test fires, or None."""
    days: list[float] = []
    dvals: list[float] = []
    margin = margin_pp / 100.0
    delta = delta_pp / 100.0
    for day in range(1, HORIZON + 1):
        k = rng.choice(arrival)
        for _ in range(int(k)):
            imp = rng.uniform(imp_lo, imp_hi)
            p = min(max(imp + delta, 0.02), 0.98)
            hit = 1.0 if rng.random() < p else 0.0
            days.append(float(day))
            dvals.append(hit - imp)
        if not dvals:
            continue
        sw = 0.0
        sww = 0.0
        swd = 0.0
        swdd = 0.0
        for t, d in zip(days, dvals):
            w = 0.5 ** ((day - t) / HALF_LIFE)
            sw += w
            sww += w * w
            swd += w * d
            swdd += w * d * d
        n_eff = sw * sw / sww
        if n_eff < n_min:
            continue
        dbar = swd / sw
        var = swdd / sw - dbar * dbar
        if var <= 0:
            continue
        se = math.sqrt(var * DEFF / n_eff)
        if (dbar + margin) / se < Z_SUNSET:
            return day
    return None


def block_b(trials: int, rng) -> None:
    print("=" * 78)
    print(
        f"BLOCK B - NULL false-sunset rate (true dev = 0, {trials} trials, "
        f"{HORIZON}-day horizon of daily peeks, decay 90d, DEFF {DEFF})"
    )
    print("=" * 78)
    print(f"{'margin_min':>14s} " + " ".join(f"n_min={n:>3d}" for n in (40, 60, 100)))
    for margin in (0, 2, 3, 5):
        row = []
        for n_min in (40, 60, 100):
            fired = sum(
                1
                for _ in range(trials)
                if run_tier_trial(0, margin, n_min, FILLER_ARRIVAL, *FILLER_IMP, rng) is not None
            )
            row.append(f"{fired / trials * 100:6.1f}%")
        print(f"margin={margin}pp  " + " ".join(f"{r:>9s}" for r in row))
    mc = math.sqrt(0.03 * 0.97 / trials) * 100
    print(f"(Monte Carlo error at a 3% rate ~ +/-{mc:.1f}pp)\n")


def block_c(trials: int, rng) -> None:
    print("=" * 78)
    print(
        f"BLOCK C - time-to-detect a degraded tier ({trials} trials, "
        f"margin=3pp, n_min=60 unless noted)"
    )
    print("=" * 78)
    cases = [
        ("filler tier true dev =  -5pp", -5, 3, 60, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("filler tier true dev = -10pp", -10, 3, 60, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("filler tier true dev = -10pp, margin=2", -10, 2, 60, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("filler tier true dev = -15pp", -15, 3, 60, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("filler  -10pp, margin=0,  n_min=40", -10, 0, 40, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("filler  -10pp, margin=5, n_min=100", -10, 5, 100, FILLER_ARRIVAL, FILLER_IMP, 1.4),
        ("anchor tier true dev = -10pp", -10, 3, 60, ANCHOR_ARRIVAL, ANCHOR_IMP, 4.0),
        ("anchor tier true dev =  -5pp", -5, 3, 60, ANCHOR_ARRIVAL, ANCHOR_IMP, 4.0),
        ("anchor tier true dev = -10pp, margin=2", -10, 2, 60, ANCHOR_ARRIVAL, ANCHOR_IMP, 4.0),
    ]
    # arrival sensitivity: current Jan-1 pace ~3 fillers/day, ~9 anchors/day
    fast_filler = [1, 2, 3, 3, 4, 5]  # mean 3.0/day
    cases.append(
        ("filler -10pp @3/day, margin=2, n_min=60", -10, 2, 60, fast_filler, FILLER_IMP, 3.0)
    )
    print(f"{'case':>36s} {'median d':>9s} {'75th':>6s} {'90th':>6s} {'P(detect<=200d)':>15s}")
    for label, dpp, margin, n_min, arrival, imps, rate in cases:
        days_list = []
        n_fire = 0
        for _ in range(trials):
            d = run_tier_trial(dpp, margin, n_min, arrival, *imps, rng)
            if d is not None:
                n_fire += 1
                days_list.append(d)
        days_list.sort()
        if not days_list:
            print(f"{label:>36s} {'never':>9s}")
            continue
        med = days_list[len(days_list) // 2]
        p75 = days_list[int(len(days_list) * 0.75)]
        p90 = days_list[int(len(days_list) * 0.90)]
        print(f"{label:>36s} {med:>8d}d {p75:>5d}d {p90:>5d}d {n_fire / trials * 100:>14.1f}%")
    print(
        "(legs/day assumed: fillers 1.4, anchors 4.0; halve the day counts"
        " if arrival is ~2x, e.g. the 2027-01-01 pace of ~3 tickets/day)\n"
    )


# --------------------------------------------------- block D: paired test ---
def paired_day_diff(rng) -> float:
    """One day of paired challenger-vs-incumbent tickets under the NULL
    (both rules equally good). Shared 3-anchor spine (p=0.78 each), each arm
    adds its own filler (p=0.55); ticket pays combined 6.0x, stake 1u.
    Returns challenger units - incumbent units for the day (2 tickets/day).
    """
    diff = 0.0
    for _ in range(2):  # 2 tickets/day
        anchors_win = all(rng.random() < 0.78 for _ in range(3))
        fc = rng.random() < 0.55
        fi = rng.random() < 0.55
        wc = 1.0 if (anchors_win and fc) else -1.0
        wi = 1.0 if (anchors_win and fi) else -1.0
        # pay 6.0x on win -> +5u, -1u on loss
        uc = 5.0 if wc > 0 else -1.0
        ui = 5.0 if wi > 0 else -1.0
        diff += uc - ui
    return diff


def block_d(trials: int, rng) -> None:
    print("=" * 78)
    print(
        f"BLOCK D - paired sunrise test false-switch rate under NULL "
        f"({trials} trials, {HORIZON}-day horizon)"
    )
    print("=" * 78)
    print("Test A (raw): switch if day-level mean paired units diff > 0 AND")
    print("              one-sided z > 1.645 at n >= n_min days (DEFF 1.5)")
    print("Test B (+perm): A AND observed dbar exceeds the 95th percentile of")
    print("              100 sign-flip permutations of the same day diffs")

    def perm_passes(diffs: list[float], dbar: float) -> bool:
        n = len(diffs)
        hits = 0
        for _ in range(100):
            s = [d if rng.random() < 0.5 else -d for d in diffs]
            if sum(s) / n >= dbar:
                hits += 1
        return hits <= 5  # observed in top 5% of permutation null

    for n_min in (20, 30, 60, 100):
        switched_a = 0
        switched_b = 0
        for _ in range(trials):
            diffs: list[float] = []
            done_a = done_b = False
            for day in range(1, HORIZON + 1):
                diffs.append(paired_day_diff(rng))
                if day < n_min:
                    continue
                n = len(diffs)
                dbar = sum(diffs) / n
                var = sum((x - dbar) ** 2 for x in diffs) / (n - 1)
                se = math.sqrt(var * DEFF / n)
                if se > 0 and dbar > 0 and dbar / se > 1.645:
                    if not done_a:
                        switched_a += 1
                        done_a = True
                    if not done_b and perm_passes(diffs, dbar):
                        switched_b += 1
                        done_b = True
                if done_a and done_b:
                    break
        print(
            f"  n_min={n_min:>3d} days: raw {switched_a / trials * 100:5.1f}%   "
            f"+perm {switched_b / trials * 100:5.1f}%"
        )
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260101)
    args = ap.parse_args()
    import random

    rng = random.Random(args.seed)
    print(
        f"321 lifecycle calibration | trials={args.trials} seed={args.seed} "
        f"DEFF={DEFF} half_life={HALF_LIFE}d horizon={HORIZON}d\n"
    )
    block_a()
    block_b(args.trials, rng)
    block_c(args.trials, rng)
    block_d(max(args.trials // 2, 100), rng)


if __name__ == "__main__":
    main()
