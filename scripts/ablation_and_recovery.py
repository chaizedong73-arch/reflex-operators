#!/usr/bin/env python3
"""
Parsimony ablation (Standard DMC vs Ramp DMC) and synthetic Parameter Recovery check
(directly addressing Perplexity Stage-2 audit recommendations).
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
from fit_and_eval import evaluate_fit, fit_dataset  # noqa: E402


def main() -> int:
    emp = json.loads((ROOT / "data" / "empirical" / "empirical_benchmarks.json").read_text(encoding="utf-8"))
    fitted = json.loads((ROOT / "data" / "empirical" / "fitted_model_benchmarks.json").read_text(encoding="utf-8"))

    # 1. Parsimony comparison: Standard DMC (early_ctrl_ratio=1.0, fixed no-ramp) vs Full
    ablation = {}
    for ds_name, ckeys in [("ulrich2015_flanker", ("comp", "incomp")), ("ulrich2015_simon", ("comp", "incomp"))]:
        fp = dict(fitted[ds_name]["fitted_params"])
        full_ev = fitted[ds_name]["evaluation"]

        no_ramp_p = DMCParams(**{**fp, "early_ctrl_ratio": 1.0})
        no_ramp_sim = simulate_condition_batch(no_ramp_p, n_trials_per_cond=3500, seed=2026, dt_ms=2.0)
        no_ramp_ev = evaluate_fit(no_ramp_sim, emp[ds_name], ckeys)
        ablation[ds_name] = {
            "full_dmc_weighted_rmse_ms": full_ev["dmc_weighted_rmse_ms"],
            "no_ramp_dmc_weighted_rmse_ms": no_ramp_ev["dmc_weighted_rmse_ms"],
            "full_caf_rmse": full_ev["caf_rmse"],
            "no_ramp_caf_rmse": no_ramp_ev["caf_rmse"],
        }

    # 2. Parameter recovery test (generate synthetic truth -> recover key parameters)
    truth_cases = [
        ("flanker_like", DMCParams(amp=16.0, tau_ms=85.0, drift_c=0.50, drift_sd=0.06, boundary=58.0, sigma=4.2, t_nd_mean=290.0, t_nd_sd=26.0, x0_jitter=18.0, early_ctrl_ratio=1.0)),
        ("simon_like", DMCParams(amp=18.0, tau_ms=34.0, drift_c=0.48, drift_sd=0.06, boundary=56.0, sigma=4.2, t_nd_mean=285.0, t_nd_sd=28.0, x0_jitter=18.0, early_ctrl_ratio=1.0)),
    ]
    recovery = {}
    for label, tp in truth_cases:
        synth_obs = simulate_condition_batch(tp, n_trials_per_cond=3000, seed=777, dt_ms=2.0)
        init_guess = DMCParams(amp=12.0, tau_ms=60.0, drift_c=0.44, drift_sd=0.04, boundary=54.0, sigma=4.0, t_nd_mean=275.0, t_nd_sd=30.0, x0_jitter=12.0, early_ctrl_ratio=1.0)
        rec_p, rec_ev = fit_dataset(synth_obs, init_guess, cond_keys=("comp", "incomp"), rounds=2)
        recovery[label] = {
            "true": {"amp": tp.amp, "tau_ms": tp.tau_ms, "drift_c": tp.drift_c, "boundary": tp.boundary, "t_nd_mean": tp.t_nd_mean},
            "recovered": {"amp": round(rec_p.amp, 2), "tau_ms": round(rec_p.tau_ms, 2), "drift_c": round(rec_p.drift_c, 3), "boundary": round(rec_p.boundary, 2), "t_nd_mean": round(rec_p.t_nd_mean, 2)},
            "recovery_weighted_rmse_ms": rec_ev["dmc_weighted_rmse_ms"],
        }

    out = {"parsimony_ablation": ablation, "parameter_recovery": recovery}
    out_path = ROOT / "data" / "empirical" / "ablation_and_recovery.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
