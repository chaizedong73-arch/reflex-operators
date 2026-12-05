"""Pure white-background psychological benchmark scenarios (domain-agnostic)."""

from __future__ import annotations

from .models import (
    AgentProfile,
    BodyState,
    CapabilityProfile,
    ConditionedArc,
    EmotionState,
    MaskReflex,
    StimulusEvent,
)


def make_gynophobic_speaker_scenario() -> tuple[AgentProfile, StimulusEvent, StimulusEvent]:
    """
    User's benchmark case:
    A young man with mild fear of women speaks fluently at a safe 5m distance (expected script),
    then suddenly encounters an unexpected micro-action (script break / generalized cue).
    """
    agent = AgentProfile(
        agent_id="gynophobic_speaker",
        display_name="5米内侃侃而谈的恐女男生",
        body=BodyState(energy=0.82, pain=0.0, heart_rate_bpm=78, arousal=0.22, tension=0.18),
        emotion=EmotionState(valence=0.15, vigilance=0.18, dread=0.08, irritability=0.05, ease=0.58),
        capability=CapabilityProfile(embodied_skill=0.25, external_leverage=0.10, leverage_internalized=0.20),
        conditioned_arcs=[
            ConditionedArc(
                arc_id="ARC_FEMALE_PROXIMITY_BREAK",
                name="异性预期外近身警报",
                cue_features={
                    "female_presence": 0.9,
                    "unexpected_movement": 1.0,
                    "personal_space_shift": 0.85,
                    "direct_eye_lock": 0.6,
                },
                expectation_break_weight=1.0,
                base_threshold=0.38,
                emotion_channel="vigilance",
                reflex_gain=0.95,
                somatic_tags=["后颈一紧", "呼吸顿了半瞬"],
                awareness_leak_prob=0.24,
                vague_intuition="突然觉得离得有点太近，莫名心里咯噔一下",
            )
        ],
        mask=MaskReflex(
            name="保持健谈社交面具",
            suppression_gain=0.86,
            social_sensitivity=0.90,
            mask_style="keep_talking_smoothly",
            surface_action_hint="脸上仍保持礼貌微倾的笑意，嘴里继续把刚才的话题接完",
            leakage_channels=[
                "语速不自觉加快了半拍",
                "垂在身侧的手指无意识攥紧半秒又松开",
                "视线匆匆错开半寸再拉回",
            ],
        ),
    )

    safe_routine = StimulusEvent(
        label="对照组：5米外女生按预期点头微笑听讲",
        features={"female_presence": 0.9, "unexpected_movement": 0.0, "personal_space_shift": 0.0},
        prediction_error=0.05,
        social_exposure=0.75,
        window_ms=500,
    )
    unexpected_shift = StimulusEvent(
        label="实验组：交谈中女生毫无预兆前倾半步、直视发问",
        features={
            "female_presence": 0.9,
            "unexpected_movement": 0.92,
            "personal_space_shift": 0.78,
            "direct_eye_lock": 0.8,
        },
        prediction_error=0.88,
        social_exposure=0.85,
        window_ms=500,
    )
    return agent, safe_routine, unexpected_shift


def make_capability_split_agents() -> tuple[list[AgentProfile], StimulusEvent]:
    """
    Demonstrate how capability/resources modulate the <=500ms chain differently:
      1) Weak + No resources -> full surge + freeze/appease
      2) Weak body + Un-internalized hidden leverage -> still flinches early, late counter-pull
      3) Embodied veteran -> threat threshold so high the generalized cue barely fires
    """
    arc = ConditionedArc(
        arc_id="ARC_AUTHORITY_PRESSURE",
        name="上位者突然冷脸施压",
        cue_features={"cold_stare": 0.9, "power_threat": 0.9, "sudden_silence": 0.8},
        expectation_break_weight=0.85,
        base_threshold=0.35,
        emotion_channel="dread",
        reflex_gain=0.92,
        somatic_tags=["胃部一沉", "咽了口干唾沫"],
        awareness_leak_prob=0.55,
        vague_intuition="这眼神不对，要出事",
    )

    no_leverage = AgentProfile(
        agent_id="weak_no_leverage",
        display_name="无实力无底牌的普通人",
        body=BodyState(energy=0.6, pain=0.1, heart_rate_bpm=82, arousal=0.3, tension=0.3),
        emotion=EmotionState(valence=-0.1, vigilance=0.3, dread=0.2, irritability=0.05, ease=0.3),
        capability=CapabilityProfile(embodied_skill=0.1, external_leverage=0.0, leverage_internalized=0.0),
        conditioned_arcs=[arc],
        mask=MaskReflex(
            name="顺从赔笑压制",
            suppression_gain=0.62,
            social_sensitivity=0.85,
            mask_style="appease_and_shrink",
            surface_action_hint="下意识低半寸视线，挤出顺从点头的姿态",
            leakage_channels=["喉结上下滚了一下", "脚尖微不可察地往后挪了半寸", "开口嗓音发紧"],
        ),
    )

    new_leverage = AgentProfile(
        agent_id="weak_with_new_card",
        display_name="身弱但刚握有隐秘底牌的人",
        body=BodyState(energy=0.6, pain=0.1, heart_rate_bpm=82, arousal=0.3, tension=0.3),
        emotion=EmotionState(valence=0.1, vigilance=0.25, dread=0.15, irritability=0.05, ease=0.4),
        capability=CapabilityProfile(embodied_skill=0.12, external_leverage=0.88, leverage_internalized=0.20),
        conditioned_arcs=[arc],
        mask=MaskReflex(
            name="藏牌装乖压制",
            suppression_gain=0.85,
            social_sensitivity=0.85,
            mask_style="hide_trump_card",
            surface_action_hint="先乖乖低头应声，不把手里底牌露出一星半点",
            leakage_channels=["指尖往袖口缩了半寸", "眼底极快掠过一丝定意又垂下"],
        ),
    )

    embodied_veteran = AgentProfile(
        agent_id="embodied_veteran",
        display_name="久经场面、实力内化的老手",
        body=BodyState(energy=0.88, pain=0.0, heart_rate_bpm=66, arousal=0.12, tension=0.1),
        emotion=EmotionState(valence=0.05, vigilance=0.15, dread=0.0, irritability=0.05, ease=0.8),
        capability=CapabilityProfile(embodied_skill=0.90, external_leverage=0.75, leverage_internalized=0.92),
        conditioned_arcs=[arc],
        mask=MaskReflex(
            name="松弛客套面具",
            suppression_gain=0.90,
            social_sensitivity=0.60,
            mask_style="casual_appraisal",
            surface_action_hint="神色毫无波澜，甚至顺手慢条斯理理了理衣袖",
            leakage_channels=["眉梢极轻地挑了一下"],
        ),
    )

    pressure_event = StimulusEvent(
        label="高压突发：对方突然止笑，冷眼盯着你沉默两秒",
        features={"cold_stare": 0.95, "power_threat": 0.85, "sudden_silence": 0.9},
        prediction_error=0.82,
        social_exposure=0.9,
        window_ms=500,
    )
    return [no_leverage, new_leverage, embodied_veteran], pressure_event


def make_carryover_collision_scenario() -> tuple[AgentProfile, AgentProfile, StimulusEvent]:
    """
    Demonstrate emotional carryover x generalized cue:
    Two identical commuters receive the exact same ambiguous shoulder bump;
    one is relaxed, the other just endured an unfair reprimand 10 seconds ago.
    """
    arc = ConditionedArc(
        arc_id="ARC_HOSTILE_INTRUSION",
        name="边界侵犯泛化应激",
        cue_features={"physical_bump": 0.85, "ambiguous_tone": 0.7},
        expectation_break_weight=0.7,
        base_threshold=0.45,
        emotion_channel="irritability",
        reflex_gain=0.85,
        somatic_tags=["肩背猛地一僵", "牙关咬紧"],
        awareness_leak_prob=0.50,
        vague_intuition="这人故意撞我还是赶着投胎",
    )
    mask = MaskReflex(
        name="都市体面息事宁人",
        suppression_gain=0.76,
        social_sensitivity=0.7,
        mask_style="terse_nod",
        surface_action_hint="面无表情吐出一句硬邦邦的“没事”继续往前走",
        leakage_channels=["下颌线瞬间绷硬", "吐字比平时重了一分"],
    )

    calm = AgentProfile(
        agent_id="calm_commuter",
        display_name="心情平和的通勤者",
        body=BodyState(energy=0.85, pain=0.0, heart_rate_bpm=70, arousal=0.15, tension=0.1),
        emotion=EmotionState(valence=0.2, vigilance=0.1, dread=0.0, irritability=0.05, ease=0.7),
        capability=CapabilityProfile(embodied_skill=0.35, external_leverage=0.2),
        conditioned_arcs=[arc],
        mask=mask,
    )
    bruised = AgentProfile(
        agent_id="bruised_commuter",
        display_name="刚受完窝囊气的通勤者",
        body=BodyState(energy=0.45, pain=0.05, heart_rate_bpm=92, arousal=0.55, tension=0.5),
        emotion=EmotionState(valence=-0.65, vigilance=0.4, dread=0.05, irritability=0.75, ease=0.15),
        capability=CapabilityProfile(embodied_skill=0.35, external_leverage=0.2),
        conditioned_arcs=[arc],
        mask=mask,
    )
    bump = StimulusEvent(
        label="模糊刺激：走廊里被人擦肩撞了一下，对方含糊说了句不好意思",
        features={"physical_bump": 0.78, "ambiguous_tone": 0.65},
        prediction_error=0.60,
        social_exposure=0.6,
        window_ms=500,
    )
    return calm, bruised, bump
