"""Optional zero-dependency adapter translating a ReflexTrace into non-metacognitive LLM prompt directives."""

from __future__ import annotations

from .models import ReflexTrace


def trace_to_prompt_directives(trace: ReflexTrace) -> str:
    """
    Convert a sub-500ms ReflexTrace into grounded behavioral constraints for downstream writers/LLMs,
    preventing metacognitive self-narration ("I noticed my defense mechanism") and time-skipping.
    """
    leaks = "、".join(trace.micro_leakages) if trace.micro_leakages else "无明显外泄"
    awareness_rule = (
        "当事人几乎未意识到刚发生过情绪/警惕波动，严禁写成“他冷静分析/意识到自己触发了恐惧”。"
        if trace.conscious_awareness < 0.40
        else "当事人仅能感到模糊直觉（说不清具体成因），不可进行宏观复盘。"
    )
    return "\n".join(
        [
            f"【0~{trace.window_ms}ms 潜意识反射结算 · {trace.agent_id}】",
            f"- 刺激事件：{trace.stimulus_label}",
            f"- 内部瞬时涌浪：{trace.peak_internal_surge:.2f}（注意窄化={trace.attention_narrowing:.2f}，心率={trace.next_body.heart_rate_bpm}bpm）",
            f"- 表面压制后外显：{trace.surface_behavior}（外显扰动={trace.surface_disturbance:.2f}）",
            f"- 不可控微泄露：{leaks}",
            f"- 意识觉察边界（{trace.conscious_awareness:.2f}）：{awareness_rule}",
            f"- 500ms 终点表层余味：{trace.post_500ms_residue}",
        ]
    )
