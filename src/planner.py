"""Prospective paired switchback design assurance. Synthetic calibration data only."""
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, t

from .experiment import per_pair

SEED = 42613
REPLICATES = 5000
SIZES = (40, 80, 160, 240, 320, 480, 640)
CONVERSION = (0., .75, 1.50, 2.25)
HARM = (0., .15, .35, .50)
MARGIN = .35
TARGET = .80
# (spread multiplier, extra capacity contrast half-widths, extra sequence contrast).
SETTINGS = {
    "reference": (1., (0., 0.), (0., 0.)),
    "stress": (1.35, (1.20, .30), (.75, .15)),
}


def pair_bank(data):
    """Join the two clock-time-matched contrasts by independent randomization unit."""
    x = per_pair(data, "orders", 30).rename(columns={"delta_pp": "conversion_pp"})
    y = per_pair(data, "late_orders", 30).rename(columns={"delta_pp": "late_pp"})
    df = x.merge(y, on=["pair_id", "zone_type"], validate="one_to_one")
    if len(df) != len(x) or len(df) != len(y) or df.isna().any().any():
        raise ValueError("Every pair needs both outcomes and its capacity label")
    return df.sort_values("pair_id").reset_index(drop=True)


def margins_from_pairs(draw):
    """Bounds of the two paired, two-sided 95% t intervals; one row per trial."""
    x = np.asarray(draw, dtype=float)
    if x.ndim != 3 or x.shape[1] < 2 or x.shape[2] != 2:
        raise ValueError("Expected a trials x pairs x 2 array with at least two pairs")
    n = x.shape[1]
    mu = x.mean(axis=1)
    w = t.ppf(.975, n-1) * x.std(axis=1, ddof=1)/np.sqrt(n)
    return mu[:, 0]-w[:, 0], mu[:, 1]+w[:, 1]


def wilson(k, b):
    """Pointwise 95% Monte Carlo binomial interval, including zero/all successes."""
    if not 0 <= k <= b or b < 1:
        raise ValueError("Invalid binomial result")
    z = norm.ppf(.975)
    p = k/b
    denom = 1+z*z/b
    center = (p+z*z/(2*b))/denom
    half = z*np.sqrt(p*(1-p)/b+z*z/(4*b*b))/denom
    return max(0., center-half), min(1., center+half)


def pass_counts(lo, hi, conv, harm):
    benefit = np.asarray(lo)+conv > 0.
    safe = np.asarray(hi)+harm < MARGIN
    return int(benefit.sum()), int(safe.sum()), int((benefit & safe).sum())


def simulate(bank, reps=REPLICATES, seed=SEED, sizes=SIZES):
    """Bootstrap paired residuals with nested sizes; locations shift both CI bounds."""
    if reps < 1 or min(sizes) < 2:
        raise ValueError("Positive replications and sizes >=2 are required")
    bank = bank.sort_values("pair_id")
    base = bank[["conversion_pp", "late_pp"]].to_numpy().copy()
    base -= base.mean(axis=0)  # Input effects are the true means by construction.
    cap = (bank.zone_type == "Tight").to_numpy(dtype=float)
    if set(cap) != {0., 1.}:
        raise ValueError("Two reference capacity types are required for stress testing")
    cap = 2*(cap-cap.mean())
    rng = np.random.default_rng(seed)
    runs = {(s,n): [] for s,n in product(SETTINGS, sizes)}
    nmax = max(sizes)
    # A shared trial has the same sampled pairs in every scenario and nested size.
    # Draw indices and balanced-in-expectation AB/BA sequence signs together.
    for start in range(0,reps,100):
        b = min(reps-start,100)
        idx = rng.integers(len(bank), size=(b,nmax))
        order = 2*rng.integers(0,2,size=(b,nmax))-1
        for s,(scale, het, seq) in SETTINGS.items():
            d = scale*base[idx] + cap[idx,None]*np.array(het) + order[:,:,None]*np.array(seq)
            for n in sizes:
                lo, hi = margins_from_pairs(d[:,:n])
                runs[s,n].append(np.column_stack((lo,hi)))
    raw = []
    rows = []
    for (s,n), blocks in runs.items():
        both = np.vstack(blocks)
        low, high = both.T
        raw.append(pd.DataFrame({"setting":s,"pairs":n,"trial":np.arange(1,reps+1),
                                 "zero_conversion_lower_pp":low,"zero_late_upper_pp":high}))
        for c,h in product(CONVERSION,HARM):
            bc,sc,jc = pass_counts(low,high,c,h)
            lo,hi = wilson(jc,reps)
            rows.append(dict(setting=s,pairs=n,conversion_pp=c,late_pp=h,trials=reps,
                             benefit_pass=bc,safety_pass=sc,both_pass=jc,
                             p_benefit=bc/reps,p_safety=sc/reps,p_both=jc/reps,
                             mc_lower=lo,mc_upper=hi,
                             false_rollout_scenario=(c<=0 or h>=MARGIN)))
    return pd.DataFrame(rows), pd.concat(raw,ignore_index=True)


def first_supported(frame, target=TARGET):
    """A planning screen, not simultaneous inference for a minimum sample size."""
    passed = frame.loc[frame.mc_lower>=target,"pairs"]
    return None if passed.empty else int(passed.min())

