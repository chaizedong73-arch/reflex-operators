"""Core data models for the sub-500ms pre-conscious human reaction operator pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def clamp01(value: float) -> float:
    """Clamp any float into [0.0, 1.0]."""
    return max(0.0, min(1.0, float(value)))


@dataclass
class BodyState:
    """Immediate somatic hardware baseline (0~200ms constraint layer)."""

    energy: float = 0.8              # 0=exhausted, 1=rested
    pain: float = 0.0                # 0=none, 1=severe physical pain
    heart_rate_bpm: int = 72         # baseline BPM
    arousal: float = 0.2             # 0=calm, 1=hyper-aroused
    tension: float = 0.15            # 0=relaxed, 1=rigid


@dataclass
class EmotionState:
    """Pre-stimulus emotional carryover + surge channels."""

    valence: float = 0.0             # -1.0 (negative) to +1.0 (positive)
    vigilance: float = 0.1           # alertness / guardedness [0..1]
    dread: float = 0.0               # fear / visceral unease [0..1]
    irritability: float = 0.1        # latent frustration / snap readiness [0..1]
    ease: float = 0.5                # sense of safety / looseness [0..1]


@dataclass
class CapabilityProfile:
    """Split capability model: internalized muscle-memory vs external/late leverage."""

    embodied_skill: float = 0.2       # internalized combat/social mastery (acts at 0~200ms)
    external_leverage: float = 0.0    # resources/status/hidden trump card (acts late ~280-450ms)
    leverage_internalized: float = 0.2  # 0=brand new tool, 1=second nature


@dataclass
class ConditionedArc:
    """Pre-compiled neural conditioned reflex arc triggered by generalized cues."""

    arc_id: str
    name: str
    cue_features: dict[str, float]        # generalized feature weights
    expectation_break_weight: float = 0.5 # sensitivity to script violation / prediction error
    base_threshold: float = 0.35          # lower = easier to fire
    emotion_channel: str = "vigilance"    # vigilance | dread | irritability
    reflex_gain: float = 0.85             # strength of surge when triggered
    pulse_tau_ms: float = 79.0            # automatic pulse timescale (38ms transient vs 79-140ms sustained)
    somatic_tags: list[str] = field(default_factory=lambda: ["呼吸一窒", "肩颈骤紧"])
    awareness_leak_prob: float = 0.22     # how likely conscious awareness notices it
    vague_intuition: str = "莫名心里咯噔一下"


@dataclass
class MaskReflex:
    """Automatic social-suppression conditioned reflex (calibrated to SSRT ~246-261ms)."""

    name: str = "社交自保压制"
    suppression_gain: float = 0.78        # 0=transparent, 1=iron poker face
    social_sensitivity: float = 0.8       # scales suppression when observed
    inhibition_onset_ms: float = 255.0    # empirical SSRT onset (Hedge et al., 2018)
    early_ctrl_ratio: float = 0.72        # initial control ratio before ramp completes
    mask_ramp_ms: float = 80.0            # suppression ramp timescale (Ulrich 2015 CAF fit)
    mask_style: str = "keep_talking_smoothly"
    surface_action_hint: str = "顺着话头照常接话，脸上挂着惯常的礼貌弧度"
    leakage_channels: list[str] = field(
        default_factory=lambda: [
            "语速快了半拍",
            "指节在身侧无意识收紧又松开",
            "呼吸卡顿了一瞬",
            "眼神飘开半寸又强行拉回",
        ]
    )


@dataclass
class StimulusEvent:
    """An incoming micro-event at t=0ms."""

    label: str
    features: dict[str, float]            # feature intensities [0..1]
    prediction_error: float = 0.0         # 0=expected routine, 1=total ambush/script break
    social_exposure: float = 0.5          # 0=alone, 1=high-stakes audience/hierarchy
    window_ms: int = 500                  # total available window (e.g. 150ms blitz vs 500ms)


@dataclass
class AgentProfile:
    """Complete pre-conscious agent state snapshot."""

    agent_id: str
    display_name: str
    body: BodyState
    emotion: EmotionState
    capability: CapabilityProfile
    conditioned_arcs: list[ConditionedArc] = field(default_factory=list)
    mask: MaskReflex = field(default_factory=MaskReflex)
    defense_habit: str = "rationalize_and_smooth_over"


@dataclass
class ReflexPulse:
    """Single millisecond-stamped event inside the 0~500ms window."""

    t_ms: int
    operator: str
    phase: str
    channel: str
    delta: float
    summary: str
    conscious: bool = False


@dataclass
class ReflexTrace:
    """Final observable + sub-threshold output of a <=500ms reflex cycle."""

    agent_id: str
    stimulus_label: str
    window_ms: int
    pulses: list[ReflexPulse]
    triggered_arcs: list[str]
    peak_internal_surge: float
    surface_disturbance: float
    collision_intensity: float
    attention_narrowing: float
    micro_leakages: list[str]
    surface_behavior: str
    conscious_awareness: float
    post_500ms_residue: str
    next_body: BodyState
    next_emotion: EmotionState
    trial_rt_ms: float | None = None
    reflex_slip: bool = False
    dmc_params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "stimulus": self.stimulus_label,
            "window_ms": self.window_ms,
            "triggered_arcs": self.triggered_arcs,
            "peak_internal_surge": round(self.peak_internal_surge, 3),
            "surface_disturbance": round(self.surface_disturbance, 3),
            "collision_intensity": round(self.collision_intensity, 3),
            "attention_narrowing": round(self.attention_narrowing, 3),
            "trial_rt_ms": round(self.trial_rt_ms, 2) if self.trial_rt_ms is not None else None,
            "reflex_slip": self.reflex_slip,
            "dmc_params": self.dmc_params,
            "micro_leakages": self.micro_leakages,
            "surface_behavior": self.surface_behavior,
            "conscious_awareness": round(self.conscious_awareness, 3),
            "post_500ms_residue": self.post_500ms_residue,
            "timeline_ms": [
                {
                    "t_ms": p.t_ms,
                    "operator": p.operator,
                    "phase": p.phase,
                    "channel": p.channel,
                    "delta": round(p.delta, 3),
                    "conscious": p.conscious,
                    "summary": p.summary,
                }
                for p in sorted(self.pulses, key=lambda x: x.t_ms)
            ],
        }


@dataclass
class ReflexContext:
    """Mutable working blackboard passed through the operator chain."""

    agent: AgentProfile
    stimulus: StimulusEvent
    pulses: list[ReflexPulse] = field(default_factory=list)

    # Intermediate neural signals computed along 0..500ms
    arc_activations: list[tuple[ConditionedArc, float]] = field(default_factory=list)
    somatic_tags: list[str] = field(default_factory=list)
    attention_narrowing: float = 0.0
    raw_surge: float = 0.0
    dominant_channel: str = "vigilance"
    stabilization_pull: float = 0.0
    suppression_force: float = 0.0
    surface_disturbance: float = 0.0
    collision_intensity: float = 0.0
    micro_leakages: list[str] = field(default_factory=list)
    surface_behavior: str = ""
    conscious_awareness: float = 0.0
    post_500ms_residue: str = ""
    trial_rt_ms: float | None = None
    reflex_slip: bool = False
    dmc_params: dict[str, Any] = field(default_factory=dict)
    seed: int | None = 42

    # Evolved state
    next_body: BodyState = field(default_factory=BodyState)
    next_emotion: EmotionState = field(default_factory=EmotionState)
