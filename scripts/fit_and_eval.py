#!/usr/bin/env python3
"""
Fit and quantitatively evaluate `reflex_ops.dynamics` against real empirical datasets:
  1. Ulrich et al. (2015) Flanker (16 subjects, 5,373 trials)
  2. Ulrich et al. (2015) Simon (16 subjects, 5,374 trials)
  3. Hedge et al. (2018) Study 1 Raw Flanker (10 subjects, 4,792 trials)
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from reflex_ops.dynamics import DMCParams, simulate_condition_batch  # noqa: E402

EMP_PATH = ROOT / "data" / "empirical" / "empirical_benchmarks.json"


def evaluate_fit(sim: dict, obs: dict, cond_keys: tuple[str, str] = ("comp", "incomp")) -> dict:
    """Compute RMSE on 5 RT quantiles (both conditions), 5-bin CAF (both conditions), and Delta plot."""
    c_key, i_key = cond_keys
    obs_c = obs["by_condition"][c_key]
    obs_i = obs["by_condition"][i_key]
    sim_c = sim["by_condition"]["comp"]
    sim_i = sim["by_condition"]["incomp"]

    obs_qc = obs_c.get("vincentized_quantiles_10_30_50_70_90_ms") or obs_c.get("rt_quantiles_10_30_50_70_90_ms") or obs_c["quantiles_10_30_50_70_90_ms"]
    obs_qi = obs_i.get("vincentized_quantiles_10_30_50_70_90_ms") or obs_i.get("rt_quantiles_10_30_50_70_90_ms") or obs_i["quantiles_10_30_50_70_90_ms"]
    obs_caf_c = obs_c.get("vincentized_caf_5bins_fast_to_slow") or obs_c["caf_5bins_fast_to_slow"]
    obs_caf_i = obs_i.get("vincentized_caf_5bins_fast_to_slow") or obs_i["caf_5bins_fast_to_slow"]

    sim_qc = sim_c["quantiles_10_30_50_70_90_ms"]
    sim_qi = sim_i["quantiles_10_30_50_70_90_ms"]
    sim_caf_c = sim_c["caf_5bins_fast_to_slow"]
    sim_caf_i = sim_i["caf_5bins_fast_to_slow"]

    rt_sq_errs = [(a - b) ** 2 for a, b in zip(obs_qc + obs_qi, sim_qc + sim_qi)]
    caf_sq_errs = [(a - b) ** 2 for a, b in zip(obs_caf_c + obs_caf_i, sim_caf_c + sim_caf_i)]
    delta_sq_errs = [(a - b) ** 2 for a, b in zip(obs["delta_plot_ms"], sim["delta_plot_ms"])]

    rt_rmse = math.sqrt(sum(rt_sq_errs) / len(rt_sq_errs))
    caf_rmse = math.sqrt(sum(caf_sq_errs) / len(caf_sq_errs))
    delta_rmse = math.sqrt(sum(delta_sq_errs) / len(delta_sq_errs))

    # Apples-to-apples DMCfun weighted RMSE (Ulrich 2015 / DMCfun standard: 1% CAF error = 15 ms -> 1500 * caf_err)
    caf_scaled_sq = [((a - b) * 1500.0) ** 2 for a, b in zip(obs_caf_c + obs_caf_i, sim_caf_c + sim_caf_i)]
    dmc_weighted_rmse = math.sqrt((sum(rt_sq_errs) + sum(caf_scaled_sq)) / (len(rt_sq_errs) + len(caf_scaled_sq)))

    err_pen = abs(obs_c["error_rate"] - sim_c["error_rate"]) + abs(obs_i["error_rate"] - sim_i["error_rate"])
    loss = dmc_weighted_rmse + 0.35 * delta_rmse + 80.0 * err_pen

    return {
        "loss": round(loss, 3),
        "dmc_weighted_rmse_ms": round(dmc_weighted_rmse, 2),
        "rt_quantile_rmse_ms": round(rt_rmse, 2),
        "caf_rmse": round(caf_rmse, 4),
        "delta_plot_rmse_ms": round(delta_rmse, 2),
        "obs_mean_rt_ms": [obs_c["mean_correct_rt_ms"], obs_i["mean_correct_rt_ms"]],
        "sim_mean_rt_ms": [sim_c["mean_correct_rt_ms"], sim_i["mean_correct_rt_ms"]],
        "obs_error_rate": [obs_c["error_rate"], obs_i["error_rate"]],
        "sim_error_rate": [sim_c["error_rate"], sim_i["error_rate"]],
        "obs_quantiles_comp": obs_qc,
        "sim_quantiles_comp": sim_qc,
        "obs_quantiles_incomp": obs_qi,
        "sim_quantiles_incomp": sim_qi,
        "obs_caf_incomp": obs_caf_i,
        "sim_caf_incomp": sim_caf_i,
        "obs_delta_ms": obs["delta_plot_ms"],
        "sim_delta_ms": sim["delta_plot_ms"],
    }


def fit_dataset(obs: dict, init: DMCParams, cond_keys: tuple[str, str] = ("comp", "incomp"), rounds: int = 2) -> tuple[DMCParams, dict]:
    best_p = DMCParams(**init.__dict__)
    best_eval = evaluate_fit(simulate_condition_batch(best_p, n_trials_per_cond=1400, seed=101, dt_ms=2.0), obs, cond_keys)

    steps = {
        "amp": [3.5, 1.5],
        "tau_ms": [16.0, 6.0],
        "drift_c": [0.05, 0.02],
        "drift_sd": [0.04, 0.02],
        "boundary": [5.0, 2.0],
        "t_nd_mean": [14.0, 5.0],
        "t_nd_sd": [6.0, 2.5],
        "sigma": [0.5, 0.2],
        "x0_jitter": [6.0, 3.0],
        "early_ctrl_ratio": [0.14, 0.07],
        "mask_ramp_ms": [30.0, 15.0],
    }
    bounds = {
        "amp": (4.0, 38.0),
        "tau_ms": (12.0, 220.0),
        "drift_c": (0.20, 0.90),
        "drift_sd": (0.0, 0.24),
        "boundary": (32.0, 95.0),
        "t_nd_mean": (160.0, 380.0),
        "t_nd_sd": (15.0, 90.0),
        "sigma": (2.0, 7.5),
        "x0_jitter": (2.0, 34.0),
        "early_ctrl_ratio": (0.45, 1.0),
        "mask_ramp_ms": (20.0, 200.0),
    }

    for r in range(rounds):
        for field_name, step_list in steps.items():
            step = step_list[min(r, len(step_list) - 1)]
            lo, hi = bounds[field_name]
            for direction in (-1.0, 1.0):
                cand = DMCParams(**best_p.__dict__)
                val = getattr(cand, field_name) + direction * step
                if val < lo or val > hi:
                    continue
                setattr(cand, field_name, val)
                sim = simulate_condition_batch(cand, n_trials_per_cond=1400, seed=101, dt_ms=2.0)
                ev = evaluate_fit(sim, obs, cond_keys)
                if ev["loss"] < best_eval["loss"]:
                    best_p = cand
                    best_eval = ev

    # Final high-N evaluation (4000 trials/cond, dt=2ms, independent seed)
    final_sim = simulate_condition_batch(best_p, n_trials_per_cond=4000, seed=2026, dt_ms=2.0)
    final_eval = evaluate_fit(final_sim, obs, cond_keys)
    return best_p, final_eval


def main() -> int:
    emp = json.loads(EMP_PATH.read_text(encoding="utf-8"))

    fits = {}
    targets = [
        ("ulrich2015_flanker", ("comp", "incomp"), DMCParams(amp=14.0, tau_ms=85.0, drift_c=0.49, drift_sd=0.06, boundary=57.0, sigma=4.5, t_nd_mean=295.0, t_nd_sd=28.0, x0_jitter=18.0, early_ctrl_ratio=0.78, mask_ramp_ms=85.0)),
        ("ulrich2015_simon", ("comp", "incomp"), DMCParams(amp=17.0, tau_ms=32.0, drift_c=0.47, drift_sd=0.06, boundary=58.0, sigma=4.2, t_nd_mean=285.0, t_nd_sd=32.0, x0_jitter=18.0, early_ctrl_ratio=0.80, mask_ramp_ms=85.0)),
        ("hedge2018_study1_raw_flanker_10subj", ("congruent", "incongruent"), DMCParams(amp=18.0, tau_ms=125.0, drift_c=0.46, drift_sd=0.10, boundary=68.0, sigma=5.2, t_nd_mean=310.0, t_nd_sd=58.0, x0_jitter=22.0, early_ctrl_ratio=0.75, mask_ramp_ms=110.0)),
    ]
    for name, ckeys, init_p in targets:
        p, ev = fit_dataset(emp[name], init_p, cond_keys=ckeys, rounds=2)
        fits[name] = {
            "fitted_params": {k: round(v, 3) if isinstance(v, float) else v for k, v in p.__dict__.items()},
            "evaluation": ev,
        }

    out_path = ROOT / "data" / "empirical" / "fitted_model_benchmarks.json"
    out_path.write_text(json.dumps(fits, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(fits, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
