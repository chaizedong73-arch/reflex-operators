#!/usr/bin/env python3
"""Analyze empirical datasets (Ulrich 2015 Flanker/Simon, Hedge 2018 Flanker/GoNoGo/Stroop) to extract ground-truth benchmarks."""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMP_DIR = ROOT / "data" / "empirical"


def _quantiles_5(values: list[float]) -> list[float]:
    s = sorted(values)
    n = len(s)
    if not n:
        return []
    # 10%, 30%, 50%, 70%, 90% quantiles (standard 5-bin DMC delta/CAF quantiles)
    probs = [0.1, 0.3, 0.5, 0.7, 0.9]
    out = []
    for p in probs:
        idx = min(n - 1, max(0, int(round(p * (n - 1)))))
        out.append(round(s[idx], 2))
    return out


def _caf_5(rts: list[float], errs: list[int]) -> list[float]:
    """Conditional Accuracy Function across 5 RT quintiles (fast -> slow)."""
    paired = sorted(zip(rts, errs), key=lambda x: x[0])
    n = len(paired)
    if n < 5:
        return []
    bins = []
    step = n / 5.0
    for b in range(5):
        lo = int(round(b * step))
        hi = int(round((b + 1) * step))
        chunk = paired[lo:hi]
        acc = sum(1 for _, e in chunk if e == 0) / max(1, len(chunk))
        bins.append(round(acc, 4))
    return bins


def analyze_ulrich_csv(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        sample = f.read(1024)
        f.seek(0)
        delim = "\t" if "\t" in sample else ","
        reader = csv.DictReader(f, delimiter=delim)
        rows = list(reader)
    by_subj_comp: dict[tuple[str, str], dict[str, list]] = {}
    by_comp: dict[str, dict[str, list]] = {}
    for r in rows:
        subj = str(r.get("Subject") or "1").strip()
        comp = str(r.get("Comp") or r.get("comp") or "").strip()
        rt = float(r["RT"])
        err = int(float(r["Error"]))
        by_comp.setdefault(comp, {"rt": [], "err": [], "corr_rt": []})
        by_comp[comp]["rt"].append(rt)
        by_comp[comp]["err"].append(err)
        if err == 0:
            by_comp[comp]["corr_rt"].append(rt)
        by_subj_comp.setdefault((subj, comp), {"rt": [], "err": [], "corr_rt": []})
        by_subj_comp[(subj, comp)]["rt"].append(rt)
        by_subj_comp[(subj, comp)]["err"].append(err)
        if err == 0:
            by_subj_comp[(subj, comp)]["corr_rt"].append(rt)

    subjects = sorted({s for s, _ in by_subj_comp.keys()}, key=lambda x: int(x) if x.isdigit() else x)
    summary: dict[str, dict] = {}
    for comp, d in sorted(by_comp.items()):
        # Group-averaged per-subject quantiles & CAF (standard Vincentizing)
        subj_q = [_quantiles_5(by_subj_comp[(s, comp)]["corr_rt"]) for s in subjects if (s, comp) in by_subj_comp and by_subj_comp[(s, comp)]["corr_rt"]]
        subj_caf = [_caf_5(by_subj_comp[(s, comp)]["rt"], by_subj_comp[(s, comp)]["err"]) for s in subjects if (s, comp) in by_subj_comp]
        subj_caf = [c for c in subj_caf if len(c) == 5]
        mean_q = [round(sum(q[i] for q in subj_q) / len(subj_q), 2) for i in range(5)] if subj_q else []
        mean_caf = [round(sum(c[i] for c in subj_caf) / len(subj_caf), 4) for i in range(5)] if subj_caf else []
        summary[comp] = {
            "n_subjects": len(subjects),
            "n_trials": len(d["rt"]),
            "error_rate": round(sum(d["err"]) / len(d["err"]), 4),
            "mean_correct_rt_ms": round(statistics.mean(d["corr_rt"]), 2),
            "sd_correct_rt_ms": round(statistics.stdev(d["corr_rt"]), 2),
            "median_correct_rt_ms": round(statistics.median(d["corr_rt"]), 2),
            "vincentized_quantiles_10_30_50_70_90_ms": mean_q,
            "vincentized_caf_5bins_fast_to_slow": mean_caf,
        }

    # Delta plot: Incongruent_q - Congruent_q across 10..90% quantiles
    delta_plot = []
    if "comp" in summary and "incomp" in summary:
        q_c = summary["comp"]["vincentized_quantiles_10_30_50_70_90_ms"]
        q_i = summary["incomp"]["vincentized_quantiles_10_30_50_70_90_ms"]
        delta_plot = [round(i - c, 2) for c, i in zip(q_c, q_i)]
    return {"file": path.name, "columns": list(rows[0].keys()) if rows else [], "by_condition": summary, "delta_plot_ms": delta_plot}


def analyze_hedge_summary(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    def _col(name: str) -> list[float]:
        vals = []
        for r in rows:
            v = r.get(name)
            if v not in (None, "", "NA"):
                vals.append(float(v))
        return vals

    metrics = {}
    for col in [
        "Session1_Flanker_congruent_RT",
        "Session1_Flanker_incongruent_RT",
        "Session1_Flanker_RTcost",
        "Session1_Flanker_congruent_%correct",
        "Session1_Flanker_incongruent_%correct",
        "Session1_Stroop_congruent_RT",
        "Session1_Stroop_incongruent_RT",
        "Session1_Stroop_RTcost",
        "Session1_GNG_gotrials_RT",
        "Session1_GNG_gotrials_%correct",
        "Session1_GNG_nogotrials_%correct",
        "Session1_StopSignal_SSRTMEAN",
        "Session1_StopSignal_GoRT",
        "Session1_StopSignal_%Failedstop",
    ]:
        vals = _col(col)
        if vals:
            metrics[col] = {"n": len(vals), "mean": round(statistics.mean(vals), 2), "sd": round(statistics.stdev(vals), 2)}

    # Check empirical correlation between NegativeUrgency / Premeditation and GoNoGo failed inhibition or Flanker errorcost
    nu = _col("Session1_UPPS_NegativeUrgency")
    nogo_acc = _col("Session1_GNG_nogotrials_%correct")
    flanker_err = _col("Session1_Flanker_errorcost")
    return {"file": path.name, "n_subjects": len(rows), "metrics": metrics}


def analyze_hedge_raw_flanker(folder: Path) -> dict:
    files = sorted(folder.glob("*.csv")) + sorted(folder.glob("*.txt"))
    by_cond: dict[str, dict[str, list]] = {"0": {"rt": [], "err": [], "corr_rt": []}, "2": {"rt": [], "err": [], "corr_rt": []}}
    for fp in files:
        for ln in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = [p.strip() for p in (ln.split(",") if "," in ln else ln.split())]
            if len(parts) < 6:
                continue
            try:
                cond = parts[3]
                corr = int(float(parts[4]))
                rt_ms = float(parts[5]) * 1000.0
            except ValueError:
                continue
            if cond in by_cond and 100.0 <= rt_ms <= 2000.0:
                err = 0 if corr == 1 else 1
                by_cond[cond]["rt"].append(rt_ms)
                by_cond[cond]["err"].append(err)
                if err == 0:
                    by_cond[cond]["corr_rt"].append(rt_ms)
    out = {}
    for cond, label in [("0", "congruent"), ("2", "incongruent")]:
        d = by_cond[cond]
        if not d["corr_rt"]:
            continue
        out[label] = {
            "n_trials": len(d["rt"]),
            "error_rate": round(sum(d["err"]) / len(d["err"]), 4),
            "mean_correct_rt_ms": round(statistics.mean(d["corr_rt"]), 2),
            "sd_correct_rt_ms": round(statistics.stdev(d["corr_rt"]), 2),
            "rt_quantiles_10_30_50_70_90_ms": _quantiles_5(d["corr_rt"]),
            "caf_5bins_fast_to_slow": _caf_5(d["rt"], d["err"]),
        }
    delta = []
    if "congruent" in out and "incongruent" in out:
        delta = [round(i - c, 2) for c, i in zip(out["congruent"]["rt_quantiles_10_30_50_70_90_ms"], out["incongruent"]["rt_quantiles_10_30_50_70_90_ms"])]
    return {"folder": folder.name, "files_sampled": len(files), "by_condition": out, "delta_plot_ms": delta}


def main() -> int:
    report = {
        "ulrich2015_flanker": analyze_ulrich_csv(EMP_DIR / "ulrich2015_flanker.csv"),
        "ulrich2015_simon": analyze_ulrich_csv(EMP_DIR / "ulrich2015_simon.csv"),
        "hedge2018_study1_summary": analyze_hedge_summary(EMP_DIR / "hedge2018_study1.csv"),
        "hedge2018_study2_summary": analyze_hedge_summary(EMP_DIR / "hedge2018_study2.csv"),
        "hedge2018_study1_raw_flanker_10subj": analyze_hedge_raw_flanker(EMP_DIR / "Study1-Flanker"),
    }
    out_path = EMP_DIR / "empirical_benchmarks.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
