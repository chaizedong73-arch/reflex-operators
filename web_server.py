#!/usr/bin/env python3
"""Zero-dependency local HTTP testing server for reflex-operators."""

from __future__ import annotations

import argparse
import json
import math
import mimetypes
import sys
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
WEB_DIR = ROOT / "web"
DATA_DIR = ROOT / "data" / "empirical"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from reflex_ops import (  # noqa: E402
    AgentProfile,
    BodyState,
    CapabilityProfile,
    ConditionedArc,
    DMCParams,
    EmotionState,
    MaskReflex,
    StimulusEvent,
    build_default_pipeline,
    simulate_condition_batch,
    trace_to_prompt_directives,
)
from reflex_ops.scenarios import (  # noqa: E402
    make_capability_split_agents,
    make_carryover_collision_scenario,
    make_gynophobic_speaker_scenario,
)


def _preset_catalog() -> list[dict[str, Any]]:
    g_agent, g_safe, g_break = make_gynophobic_speaker_scenario()
    g_blitz = StimulusEvent(
        label="极限压缩(150ms)：刚开口就被女生突然一把拉住袖口",
        features=dict(g_break.features),
        prediction_error=0.95,
        social_exposure=0.85,
        window_ms=150,
    )
    cap_agents, pressure_ev = make_capability_split_agents()
    calm, bruised, bump = make_carryover_collision_scenario()

    def _pack(pid: str, name: str, tag: str, agent: AgentProfile, stim: StimulusEvent) -> dict[str, Any]:
        arc = agent.conditioned_arcs[0] if agent.conditioned_arcs else ConditionedArc(
            arc_id="DEFAULT", name="通用条件反射", cue_features={"cue": 1.0}
        )
        return {
            "id": pid,
            "name": name,
            "tag": tag,
            "params": {
                "agent_id": agent.agent_id,
                "display_name": agent.display_name,
                "stimulus_label": stim.label,
                "cue_match": round(
                    sum(arc.cue_features[k] * stim.features.get(k, 0.0) for k in arc.cue_features)
                    / (sum(abs(w) for w in arc.cue_features.values()) or 1.0),
                    2,
                ),
                "prediction_error": stim.prediction_error,
                "social_exposure": stim.social_exposure,
                "window_ms": stim.window_ms,
                "arc_name": arc.name,
                "base_threshold": arc.base_threshold,
                "expectation_break_weight": arc.expectation_break_weight,
                "emotion_channel": arc.emotion_channel,
                "reflex_gain": arc.reflex_gain,
                "pulse_tau_ms": arc.pulse_tau_ms,
                "awareness_leak_prob": arc.awareness_leak_prob,
                "vague_intuition": arc.vague_intuition,
                "somatic_tags": arc.somatic_tags,
                "energy": agent.body.energy,
                "pain": agent.body.pain,
                "heart_rate_bpm": agent.body.heart_rate_bpm,
                "dread": agent.emotion.dread,
                "irritability": agent.emotion.irritability,
                "vigilance": agent.emotion.vigilance,
                "embodied_skill": agent.capability.embodied_skill,
                "external_leverage": agent.capability.external_leverage,
                "leverage_internalized": agent.capability.leverage_internalized,
                "mask_name": agent.mask.name,
                "suppression_gain": agent.mask.suppression_gain,
                "social_sensitivity": agent.mask.social_sensitivity,
                "inhibition_onset_ms": agent.mask.inhibition_onset_ms,
                "early_ctrl_ratio": agent.mask.early_ctrl_ratio,
                "mask_ramp_ms": agent.mask.mask_ramp_ms,
                "surface_action_hint": agent.mask.surface_action_hint,
                "leakage_channels": agent.mask.leakage_channels,
                "seed": 42,
            },
        }

    return [
        _pack("gynophobic_safe", "5米安全脚本（未触发）", "对照组", g_agent, g_safe),
        _pack("gynophobic_break", "5米恐女·预期违背", "压制碰撞", g_agent, g_break),
        _pack("gynophobic_blitz", "150ms 极限截断", "惊跳外露", g_agent, g_blitz),
        _pack("cap_weak", "能力对比·无底牌普通人", "高涌浪", cap_agents[0], pressure_ev),
        _pack("cap_new_card", "能力对比·新握隐秘底牌", "滞后回稳", cap_agents[1], pressure_ev),
        _pack("cap_veteran", "能力对比·实力内化老手", "高阈值", cap_agents[2], pressure_ev),
        _pack("carryover_calm", "情绪对比·平和通勤者", "低底噪", calm, bump),
        _pack("carryover_bruised", "情绪对比·刚受气通勤者", "惯性降阈值", bruised, bump),
    ]


def _run_from_payload(payload: dict[str, Any]) -> dict[str, Any]:
    cue_match = max(0.0, min(1.0, float(payload.get("cue_match", 0.85))))
    arc = ConditionedArc(
        arc_id="CUSTOM_ARC",
        name=str(payload.get("arc_name") or "条件反射弧"),
        cue_features={"cue": 1.0},
        expectation_break_weight=float(payload.get("expectation_break_weight", 1.0)),
        base_threshold=float(payload.get("base_threshold", 0.38)),
        emotion_channel=str(payload.get("emotion_channel") or "vigilance"),
        reflex_gain=float(payload.get("reflex_gain", 0.92)),
        pulse_tau_ms=float(payload.get("pulse_tau_ms", 79.0)),
        somatic_tags=list(payload.get("somatic_tags") or ["后颈一紧", "呼吸顿了半瞬"]),
        awareness_leak_prob=float(payload.get("awareness_leak_prob", 0.25)),
        vague_intuition=str(payload.get("vague_intuition") or "莫名心里咯噔一下"),
    )
    agent = AgentProfile(
        agent_id=str(payload.get("agent_id") or "custom_subject"),
        display_name=str(payload.get("display_name") or "实验被试"),
        body=BodyState(
            energy=float(payload.get("energy", 0.8)),
            pain=float(payload.get("pain", 0.0)),
            heart_rate_bpm=int(float(payload.get("heart_rate_bpm", 76))),
            arousal=0.2,
            tension=0.18,
        ),
        emotion=EmotionState(
            valence=0.0,
            vigilance=float(payload.get("vigilance", 0.18)),
            dread=float(payload.get("dread", 0.08)),
            irritability=float(payload.get("irritability", 0.05)),
            ease=0.5,
        ),
        capability=CapabilityProfile(
            embodied_skill=float(payload.get("embodied_skill", 0.25)),
            external_leverage=float(payload.get("external_leverage", 0.10)),
            leverage_internalized=float(payload.get("leverage_internalized", 0.20)),
        ),
        conditioned_arcs=[arc],
        mask=MaskReflex(
            name=str(payload.get("mask_name") or "社交自保压制"),
            suppression_gain=float(payload.get("suppression_gain", 0.85)),
            social_sensitivity=float(payload.get("social_sensitivity", 0.85)),
            inhibition_onset_ms=float(payload.get("inhibition_onset_ms", 255.0)),
            early_ctrl_ratio=float(payload.get("early_ctrl_ratio", 0.72)),
            mask_ramp_ms=float(payload.get("mask_ramp_ms", 80.0)),
            surface_action_hint=str(payload.get("surface_action_hint") or "保持礼貌表情并顺着惯性动作继续"),
            leakage_channels=list(
                payload.get("leakage_channels")
                or ["语速快了半拍", "手指无意识攥紧半秒又松开", "视线飘开半寸又拉回"]
            ),
        ),
    )
    stim = StimulusEvent(
        label=str(payload.get("stimulus_label") or "实时自定义微刺激"),
        features={"cue": cue_match},
        prediction_error=float(payload.get("prediction_error", 0.85)),
        social_exposure=float(payload.get("social_exposure", 0.80)),
        window_ms=max(60, min(500, int(float(payload.get("window_ms", 500))))),
    )
    seed_raw = payload.get("seed", 42)
    seed = None if seed_raw is None else int(seed_raw)
    trace = build_default_pipeline().run(agent, stim, seed=seed)
    return {
        "ok": True,
        "trace": trace.to_dict(),
        "directives": trace_to_prompt_directives(trace),
    }


def _load_empirical() -> dict[str, Any]:
    emp_fp = DATA_DIR / "empirical_benchmarks.json"
    fit_fp = DATA_DIR / "fitted_model_benchmarks.json"
    abl_fp = DATA_DIR / "ablation_and_recovery.json"
    return {
        "empirical": json.loads(emp_fp.read_text(encoding="utf-8")) if emp_fp.exists() else {},
        "fitted": json.loads(fit_fp.read_text(encoding="utf-8")) if fit_fp.exists() else {},
        "ablation": json.loads(abl_fp.read_text(encoding="utf-8")) if abl_fp.exists() else {},
    }


def _score_batch_against_dataset(sim: dict[str, Any], obs: dict[str, Any], ds_name: str) -> dict[str, Any]:
    c_key, i_key = ("congruent", "incongruent") if "hedge" in ds_name else ("comp", "incomp")
    obs_c = obs["by_condition"][c_key]
    obs_i = obs["by_condition"][i_key]
    sim_c = sim["by_condition"]["comp"]
    sim_i = sim["by_condition"]["incomp"]

    obs_qc = obs_c.get("vincentized_quantiles_10_30_50_70_90_ms") or obs_c["rt_quantiles_10_30_50_70_90_ms"]
    obs_qi = obs_i.get("vincentized_quantiles_10_30_50_70_90_ms") or obs_i["rt_quantiles_10_30_50_70_90_ms"]
    obs_caf_c = obs_c.get("vincentized_caf_5bins_fast_to_slow") or obs_c["caf_5bins_fast_to_slow"]
    obs_caf_i = obs_i.get("vincentized_caf_5bins_fast_to_slow") or obs_i["caf_5bins_fast_to_slow"]

    sim_qc = sim_c["quantiles_10_30_50_70_90_ms"]
    sim_qi = sim_i["quantiles_10_30_50_70_90_ms"]
    sim_caf_c = sim_c["caf_5bins_fast_to_slow"]
    sim_caf_i = sim_i["caf_5bins_fast_to_slow"]

    rt_sq = [(a - b) ** 2 for a, b in zip(obs_qc + obs_qi, sim_qc + sim_qi)]
    caf_sq = [(a - b) ** 2 for a, b in zip(obs_caf_c + obs_caf_i, sim_caf_c + sim_caf_i)]
    delta_sq = [(a - b) ** 2 for a, b in zip(obs["delta_plot_ms"], sim["delta_plot_ms"])]
    caf_scaled = [((a - b) * 1500.0) ** 2 for a, b in zip(obs_caf_c + obs_caf_i, sim_caf_c + sim_caf_i)]

    return {
        "dmc_weighted_rmse_ms": round(math.sqrt((sum(rt_sq) + sum(caf_scaled)) / (len(rt_sq) + len(caf_scaled))), 2),
        "rt_quantile_rmse_ms": round(math.sqrt(sum(rt_sq) / len(rt_sq)), 2),
        "caf_rmse": round(math.sqrt(sum(caf_sq) / len(caf_sq)), 4),
        "delta_plot_rmse_ms": round(math.sqrt(sum(delta_sq) / len(delta_sq)), 2),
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


class ReflexHandler(BaseHTTPRequestHandler):
    server_version = "ReflexOpsPlayground/0.1"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, data: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/bootstrap":
            data = _load_empirical()
            self._send_json(
                {
                    "ok": True,
                    "presets": _preset_catalog(),
                    "empirical": data["empirical"],
                    "fitted": data["fitted"],
                    "ablation": data["ablation"],
                }
            )
            return

        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return
        ext_map = {
            ".html": "text/html",
            ".css": "text/css",
            ".js": "application/javascript",
            ".mjs": "application/javascript",
            ".json": "application/json",
            ".svg": "image/svg+xml",
        }
        ctype = ext_map.get(target.suffix.lower()) or mimetypes.guess_type(str(target))[0]
        raw = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            payload = self._read_json_body()
            if path == "/api/run":
                self._send_json(_run_from_payload(payload))
                return
            if path == "/api/batch":
                ds_name = str(payload.get("dataset") or "ulrich2015_flanker")
                n_trials = max(200, min(5000, int(payload.get("n_trials", 1500))))
                seed = int(payload.get("seed", 2026))
                p_in = payload.get("dmc_params") or {}
                dmc = DMCParams(
                    amp=float(p_in.get("amp", 10.5)),
                    tau_ms=float(p_in.get("tau_ms", 101.0)),
                    shape_a=float(p_in.get("shape_a", 2.0)),
                    drift_c=float(p_in.get("drift_c", 0.54)),
                    drift_sd=float(p_in.get("drift_sd", 0.02)),
                    boundary=float(p_in.get("boundary", 62.0)),
                    sigma=float(p_in.get("sigma", 4.3)),
                    t_nd_mean=float(p_in.get("t_nd_mean", 295.0)),
                    t_nd_sd=float(p_in.get("t_nd_sd", 19.5)),
                    x0_bias=float(p_in.get("x0_bias", 0.0)),
                    x0_jitter=float(p_in.get("x0_jitter", 27.0)),
                    early_ctrl_ratio=float(p_in.get("early_ctrl_ratio", 0.64)),
                    mask_ramp_ms=float(p_in.get("mask_ramp_ms", 55.0)),
                )
                sim = simulate_condition_batch(dmc, n_trials_per_cond=n_trials, seed=seed, dt_ms=2.0)
                emp_all = _load_empirical()["empirical"]
                if ds_name not in emp_all:
                    self._send_json({"ok": False, "error": f"Unknown dataset: {ds_name}"}, status=400)
                    return
                scored = _score_batch_against_dataset(sim, emp_all[ds_name], ds_name)
                self._send_json({"ok": True, "dataset": ds_name, "n_trials": n_trials, "evaluation": scored})
                return
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown API endpoint")
        except Exception as exc:
            self._send_json(
                {"ok": False, "error": str(exc), "trace": traceback.format_exc(limit=3)},
                status=400,
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Reflex Operators Local Testing Website")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18765)
    args = parser.parse_args()
    ThreadingHTTPServer.allow_reuse_address = False
    srv = ThreadingHTTPServer((args.host, args.port), ReflexHandler)
    print(f"Reflex Operators Testing Website running at http://{args.host}:{args.port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
