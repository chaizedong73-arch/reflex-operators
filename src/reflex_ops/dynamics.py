"""
Millisecond-resolution superimposed stochastic pulse-diffusion dynamics
calibrated against empirical human conflict & inhibition datasets:
  - Ulrich et al. (2015) Diffusion Model for Conflict Tasks (DMC)
  - Schurger et al. (2012) leaky/stochastic threshold crossing
  - Hedge et al. (2018) Flanker & Stop-Signal (SSRT ~246-261ms) benchmarks
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any


@dataclass
class DMCParams:
    """Parameters for superimposed automatic-pulse + controlled-mask diffusion."""

    amp: float = 17.5           # A: peak amplitude of automatic conditioned pulse
    tau_ms: float = 95.0        # tau: peak/decay timescale of automatic pulse (Simon ~30ms, Flanker ~95ms)
    shape_a: float = 2.0        # a: Gamma pulse shape parameter (peak at (a-1)*tau)
    drift_c: float = 0.46       # mu_c: full controlled/mask drift rate (units/ms)
    drift_sd: float = 0.08      # trial-to-trial drift variability (slow-error mechanism)
    boundary: float = 60.0      # b: decision threshold (+/- b)
    sigma: float = 4.3          # diffusion noise (units / sqrt(ms))
    t_nd_mean: float = 285.0    # non-decision sensory+motor delay mean (ms)
    t_nd_sd: float = 34.0       # non-decision delay SD (ms)
    x0_bias: float = 0.0        # starting-point shift from emotional carryover (-b..+b)
    x0_jitter: float = 16.0     # trial-to-trial starting-point half-width (fast-error mechanism)
    early_ctrl_ratio: float = 1.0   # initial controlled-mask strength before suppression ramp completes
    mask_ramp_ms: float = 80.0      # timescale for controlled mask to ramp to 100% drift_c
    late_boost: float = 0.0     # late leverage stabilization added to drift_c after late_onset_ms
    late_onset_ms: float = 260.0  # matches empirical SSRT (~246-261ms in Hedge 2018)


def automatic_pulse(t_ms: float, amp: float, tau_ms: float, shape_a: float = 2.0) -> float:
    """Gamma-shaped automatic conditioned activation X_a(t) from Ulrich et al. (2015)."""
    if t_ms <= 0.0 or amp == 0.0 or tau_ms <= 0.0:
        return 0.0
    a_m1 = max(0.05, shape_a - 1.0)
    ratio = t_ms / (a_m1 * tau_ms)
    if ratio <= 0.0:
        return 0.0
    val = amp * math.exp(-t_ms / tau_ms) * ((ratio * math.e) ** a_m1)
    return val


def simulate_trial(
    params: DMCParams,
    congruent: bool,
    rng: random.Random,
    dt_ms: float = 2.0,
    max_decision_ms: float = 1400.0,
) -> tuple[float, int]:
    """
    Simulate one human conflict/reflex trial.
    Returns: (total_rt_ms, error) where error=0 means controlled/target boundary (+b),
             error=1 means impulsive/reflex boundary (-b).
    """
    sign = 1.0 if congruent else -1.0
    x_ctrl = params.x0_bias + rng.uniform(-params.x0_jitter, params.x0_jitter)
    trial_drift = max(0.05, rng.gauss(params.drift_c, params.drift_sd)) if params.drift_sd > 0 else params.drift_c
    prev_xa = 0.0
    t = 0.0
    sqrt_dt = math.sqrt(dt_ms)
    noise_scale = params.sigma * sqrt_dt

    while t < max_decision_ms:
        t_next = t + dt_ms
        xa = sign * automatic_pulse(t_next, params.amp, params.tau_ms, params.shape_a)
        d_xa = xa - prev_xa
        prev_xa = xa

        # Controlled mask / inhibition ramps up smoothly across mask_ramp_ms
        ramp = 1.0 if params.mask_ramp_ms <= 0.0 or params.early_ctrl_ratio >= 0.999 else (1.0 - math.exp(-t_next / params.mask_ramp_ms))
        ctrl_scale = params.early_ctrl_ratio + (1.0 - params.early_ctrl_ratio) * ramp
        eff_drift = trial_drift * ctrl_scale
        if params.late_boost != 0.0 and t_next >= params.late_onset_ms:
            eff_drift += params.late_boost

        x_ctrl += eff_drift * dt_ms + rng.gauss(0.0, noise_scale)
        x_total = x_ctrl + xa

        if x_total >= params.boundary:
            t_nd = max(120.0, rng.gauss(params.t_nd_mean, params.t_nd_sd))
            return t_next + t_nd, 0
        if x_total <= -params.boundary:
            t_nd = max(120.0, rng.gauss(params.t_nd_mean, params.t_nd_sd))
            return t_next + t_nd, 1
        t = t_next

    t_nd = max(120.0, rng.gauss(params.t_nd_mean, params.t_nd_sd))
    return max_decision_ms + t_nd, (0 if x_ctrl >= 0 else 1)


def _quantiles_5(values: list[float]) -> list[float]:
    if not values:
        return [0.0] * 5
    s = sorted(values)
    n = len(s)
    return [round(s[min(n - 1, max(0, int(round(p * (n - 1)))))], 2) for p in (0.1, 0.3, 0.5, 0.7, 0.9)]


def _caf_5(rts: list[float], errs: list[int]) -> list[float]:
    paired = sorted(zip(rts, errs), key=lambda x: x[0])
    n = len(paired)
    if n < 5:
        return []
    out = []
    step = n / 5.0
    for b in range(5):
        lo = int(round(b * step))
        hi = int(round((b + 1) * step))
        chunk = paired[lo:hi]
        out.append(round(sum(1 for _, e in chunk if e == 0) / max(1, len(chunk)), 4))
    return out


def simulate_condition_batch(
    params: DMCParams,
    n_trials_per_cond: int = 2500,
    seed: int = 42,
    dt_ms: float = 2.0,
) -> dict[str, Any]:
    """Simulate balanced congruent + incongruent trials and compute RT quantiles, CAF, and Delta plot."""
    rng = random.Random(seed)
    out: dict[str, Any] = {}
    for label, cong in [("comp", True), ("incomp", False)]:
        rts: list[float] = []
        errs: list[int] = []
        corr_rts: list[float] = []
        for _ in range(n_trials_per_cond):
            rt, err = simulate_trial(params, congruent=cong, rng=rng, dt_ms=dt_ms)
            rts.append(rt)
            errs.append(err)
            if err == 0:
                corr_rts.append(rt)
        mean_rt = sum(corr_rts) / max(1, len(corr_rts))
        sd_rt = math.sqrt(sum((r - mean_rt) ** 2 for r in corr_rts) / max(1, len(corr_rts) - 1))
        out[label] = {
            "n_trials": n_trials_per_cond,
            "error_rate": round(sum(errs) / len(errs), 4),
            "mean_correct_rt_ms": round(mean_rt, 2),
            "sd_correct_rt_ms": round(sd_rt, 2),
            "quantiles_10_30_50_70_90_ms": _quantiles_5(corr_rts),
            "caf_5bins_fast_to_slow": _caf_5(rts, errs),
        }
    q_c = out["comp"]["quantiles_10_30_50_70_90_ms"]
    q_i = out["incomp"]["quantiles_10_30_50_70_90_ms"]
    delta = [round(i - c, 2) for c, i in zip(q_c, q_i)]
    return {"by_condition": out, "delta_plot_ms": delta}
