#!/usr/bin/env python3
"""Runnable CLI demo for the sub-500ms pre-conscious human reaction operator pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from reflex_ops import build_default_pipeline, trace_to_prompt_directives  # noqa: E402
from reflex_ops.models import StimulusEvent  # noqa: E402
from reflex_ops.scenarios import (  # noqa: E402
    make_capability_split_agents,
    make_carryover_collision_scenario,
    make_gynophobic_speaker_scenario,
)


def _print_trace(title: str, trace, show_directives: bool = False) -> None:
    print(f"\n=== {title} ===")
    print(f"刺激: {trace.stimulus_label} (窗口 <= {trace.window_ms}ms)")
    print(f"触发反射弧: {trace.triggered_arcs or ['无（维持稳态脚本）']}")
    print(
        f"内部瞬时涌浪={trace.peak_internal_surge:.2f} | "
        f"注意窄化={trace.attention_narrowing:.2f} | "
        f"外显扰动={trace.surface_disturbance:.2f} | "
        f"压制对撞={trace.collision_intensity:.2f}"
        + (f" | 单次采样RT={trace.trial_rt_ms:.1f}ms (失控滑脱={trace.reflex_slip})" if trace.trial_rt_ms else "")
    )
    print(f"外显行为: {trace.surface_behavior}")
    print(f"不可控微泄露: {trace.micro_leakages or ['无']}")
    print(f"意识觉察度={trace.conscious_awareness:.2f} | 500ms 终点表层余味: {trace.post_500ms_residue}")
    print("毫秒时间线:")
    for p in sorted(trace.pulses, key=lambda x: x.t_ms):
        tag = "显意识边缘" if p.conscious else "潜意识"
        print(f"  [{p.t_ms:>3}ms][{tag}] {p.operator:<24} | {p.phase}: {p.summary}")
    if show_directives:
        print("\n--- 下游 LLM 非元认知约束指令 ---")
        print(trace_to_prompt_directives(trace))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Sub-500ms Human Reflex Operators Demo")
    parser.add_argument("--json", action="store_true", help="Output structured JSON traces")
    parser.add_argument("--directives", action="store_true", help="Include LLM prompt directives")
    args = parser.parse_args()

    pipe = build_default_pipeline()
    results = []

    # 1. Gynophobic speaker at 5m: expected script vs unexpected script break
    agent1, safe_ev, break_ev = make_gynophobic_speaker_scenario()
    t1_safe = pipe.run(agent1, safe_ev)
    t1_break = pipe.run(agent1, break_ev)
    blitz_ev = StimulusEvent(
        label="极限压缩(150ms)：刚开口就被女生突然一把拉住袖口",
        features=break_ev.features,
        prediction_error=0.95,
        social_exposure=0.85,
        window_ms=150,
    )
    t1_blitz = pipe.run(agent1, blitz_ev)
    results.extend([
        ("场景 1A · 安全脚本（5米外按预期沟通）", t1_safe),
        ("场景 1B · 泛化刺激 + 预期违背（500ms 内瞬发又自动压平）", t1_break),
        ("场景 1C · 150ms 极限窗口（压制反射来不及启动，惊跳直出）", t1_blitz),
    ])

    # 2. Capability & resource split on the exact same threat
    agents, pressure_ev = make_capability_split_agents()
    for ag in agents:
        results.append((f"场景 2 · 能力分层对比 [{ag.display_name}]", pipe.run(ag, pressure_ev)))

    # 3. Emotional carryover x generalized cue
    calm, bruised, bump = make_carryover_collision_scenario()
    results.append(("场景 3A · 情绪平稳者遇擦肩碰撞", pipe.run(calm, bump)))
    results.append(("场景 3B · 刚受气者遇完全相同的擦肩碰撞", pipe.run(bruised, bump)))

    if args.json:
        print(json.dumps([{"title": t, "trace": tr.to_dict()} for t, tr in results], ensure_ascii=False, indent=2))
        return 0

    for title, tr in results:
        _print_trace(title, tr, show_directives=args.directives)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
