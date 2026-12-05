"""Composable sub-500ms human reflex operators."""

from __future__ import annotations

from abc import ABC, abstractmethod
from copy import deepcopy
import random

from .dynamics import DMCParams, simulate_trial
from .models import ConditionedArc, ReflexContext, ReflexPulse, clamp01


def _generalized_overlap(arc: ConditionedArc, stim_features: dict[str, float]) -> float:
    """Weighted generalized similarity between stimulus cues and a conditioned reflex arc."""
    if not arc.cue_features or not stim_features:
        return 0.0
    total_weight = sum(abs(w) for w in arc.cue_features.values()) or 1.0
    matched = sum(
        arc.cue_features[k] * clamp01(stim_features[k])
        for k in arc.cue_features
        if k in stim_features
    )
    return clamp01(matched / total_weight)


class BaseOperator(ABC):
    """Abstract base class for a single pre-conscious reaction operator."""

    name: str = "BaseOperator"
    nominal_t_ms: int = 0

    def __call__(self, ctx: ReflexContext) -> ReflexContext:
        return self.apply(ctx)

    @abstractmethod
    def apply(self, ctx: ReflexContext) -> ReflexContext:
        raise NotImplementedError


class GeneralizedStimulusOperator(BaseOperator):
    """
    [0 ~ 90 ms] Pre-conscious pattern ignition via generalized stimuli + prediction error.

    Even when a surface script looks safe, any unexpected deviation (`prediction_error`)
    that grazes a conditioned arc's generalized feature set fires before conscious thought.
    Embodied skill (`0~200ms`) raises the threat threshold; pain/fatigue lowers it.
    """

    name = "GeneralizedStimulusOp"
    nominal_t_ms = 55

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        ctx.next_body = deepcopy(ctx.agent.body)
        ctx.next_emotion = deepcopy(ctx.agent.emotion)

        body = ctx.agent.body
        emo = ctx.agent.emotion
        cap = ctx.agent.capability
        stim = ctx.stimulus

        # Embodied mastery shifts threshold up; pain, fatigue, and pre-existing dread/irritability lower it.
        fatigue_penalty = (1.0 - clamp01(body.energy)) * 0.14 + clamp01(body.pain) * 0.16
        carryover_sens = clamp01(emo.dread + emo.irritability + emo.vigilance * 0.5) * 0.14
        embodied_buffer = clamp01(cap.embodied_skill) * 0.28

        for arc in ctx.agent.conditioned_arcs:
            cue_sim = _generalized_overlap(arc, stim.features)
            if cue_sim <= 0.01:
                continue
            # Prediction error acts as an amplifier when an expected safe script breaks.
            raw_drive = cue_sim * (0.62 + 0.58 * clamp01(stim.prediction_error) * arc.expectation_break_weight)
            eff_threshold = max(0.08, arc.base_threshold + embodied_buffer - fatigue_penalty - carryover_sens)

            if raw_drive >= eff_threshold:
                activation = clamp01((raw_drive - eff_threshold * 0.45) * arc.reflex_gain)
                ctx.arc_activations.append((arc, activation))
                ctx.pulses.append(
                    ReflexPulse(
                        t_ms=min(ctx.stimulus.window_ms, self.nominal_t_ms),
                        operator=self.name,
                        phase="泛化刺激点火",
                        channel=arc.emotion_channel,
                        delta=activation,
                        conscious=False,
                        summary=(
                            f"条件反射弧「{arc.name}」被泛化线索与预期违背触发"
                            f"（匹配={cue_sim:.2f}, 激活={activation:.2f}, 阈值={eff_threshold:.2f}）"
                        ),
                    )
                )

        # Fallback baseline startle if prediction error is extreme even without specific trauma arcs
        if not ctx.arc_activations and stim.prediction_error >= 0.75:
            base_startle = clamp01((stim.prediction_error - 0.55) * (1.0 - cap.embodied_skill * 0.55))
            if base_startle > 0.12:
                ctx.raw_surge = base_startle
                ctx.pulses.append(
                    ReflexPulse(
                        t_ms=min(ctx.stimulus.window_ms, 70),
                        operator=self.name,
                        phase="突发惊跳",
                        channel="vigilance",
                        delta=base_startle,
                        conscious=False,
                        summary=f"高预期违背触发基础定向惊跳反射（强度={base_startle:.2f}）",
                    )
                )
        return ctx


class SomaticIgnitionOperator(BaseOperator):
    """
    [60 ~ 180 ms] Involuntary somatic shift & attentional narrowing before cortex appraisal.
    """

    name = "SomaticIgnitionOp"
    nominal_t_ms = 135

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        if ctx.stimulus.window_ms < 80:
            return ctx

        peak_act = max((act for _, act in ctx.arc_activations), default=ctx.raw_surge)
        if peak_act <= 0.05:
            ctx.attention_narrowing = clamp01(ctx.agent.body.arousal * 0.25)
            return ctx

        # Embodied skill dampens autonomic spike slightly at the somatic edge
        damping = 1.0 - clamp01(ctx.agent.capability.embodied_skill) * 0.35
        somatic_jump = clamp01(peak_act * damping)

        tags: list[str] = []
        for arc, _ in ctx.arc_activations:
            for t in arc.somatic_tags:
                if t not in tags:
                    tags.append(t)
        ctx.somatic_tags = tags[:4] or ["肌群微绷"]

        ctx.next_body.arousal = clamp01(ctx.next_body.arousal + somatic_jump * 0.48)
        ctx.next_body.tension = clamp01(ctx.next_body.tension + somatic_jump * 0.52)
        ctx.next_body.heart_rate_bpm = min(195, int(ctx.next_body.heart_rate_bpm + somatic_jump * 34))
        ctx.attention_narrowing = clamp01(somatic_jump * 0.78 + ctx.next_body.pain * 0.22)

        ctx.pulses.append(
            ReflexPulse(
                t_ms=min(ctx.stimulus.window_ms, self.nominal_t_ms),
                operator=self.name,
                phase="躯体本能首撞",
                channel="somatic",
                delta=somatic_jump,
                conscious=False,
                summary=(
                    f"生理反射先于意识启动（{'、'.join(ctx.somatic_tags)}；"
                    f"心率->{ctx.next_body.heart_rate_bpm}bpm，注意窄化={ctx.attention_narrowing:.2f}）"
                ),
            )
        )
        return ctx


class EmotionReflexCollisionOperator(BaseOperator):
    """
    [120 ~ 280 ms] Combines pre-existing emotional carryover with instant conditioned surges.
    """

    name = "EmotionReflexCollisionOp"
    nominal_t_ms = 210

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        if ctx.stimulus.window_ms < 140:
            return ctx

        emo = ctx.next_emotion
        # Decaying carryover from t-1
        emo.dread = clamp01(emo.dread * 0.88)
        emo.irritability = clamp01(emo.irritability * 0.88)
        emo.vigilance = clamp01(emo.vigilance * 0.86)

        channel_totals: dict[str, float] = {"vigilance": 0.0, "dread": 0.0, "irritability": 0.0}
        for arc, act in ctx.arc_activations:
            ch = arc.emotion_channel if arc.emotion_channel in channel_totals else "vigilance"
            channel_totals[ch] += act

        if not ctx.arc_activations and ctx.raw_surge > 0:
            channel_totals["vigilance"] = ctx.raw_surge

        # Add instant reflex surge onto carryover baseline
        emo.vigilance = clamp01(emo.vigilance + channel_totals["vigilance"] * 0.72 + channel_totals["dread"] * 0.35)
        emo.dread = clamp01(emo.dread + channel_totals["dread"] * 0.78)
        emo.irritability = clamp01(emo.irritability + channel_totals["irritability"] * 0.75)

        total_surge = max(
            channel_totals["vigilance"] + emo.vigilance * 0.25,
            channel_totals["dread"] + emo.dread * 0.25,
            channel_totals["irritability"] + emo.irritability * 0.25,
            ctx.raw_surge,
        )
        ctx.raw_surge = clamp01(total_surge)
        ctx.dominant_channel = max(channel_totals, key=lambda k: channel_totals[k]) if ctx.arc_activations else "vigilance"
        emo.ease = clamp01(emo.ease - ctx.raw_surge * 0.55)
        emo.valence = max(-1.0, min(1.0, emo.valence - ctx.raw_surge * 0.5))

        if ctx.raw_surge > 0.05:
            ctx.pulses.append(
                ReflexPulse(
                    t_ms=min(ctx.stimulus.window_ms, self.nominal_t_ms),
                    operator=self.name,
                    phase="情绪惯性×反射涌浪",
                    channel=ctx.dominant_channel,
                    delta=ctx.raw_surge,
                    conscious=False,
                    summary=(
                        f"前序情绪底噪与条件反射叠加，主导通道「{ctx.dominant_channel}」"
                        f"瞬间冲至 {ctx.raw_surge:.2f}"
                    ),
                )
            )
        return ctx


class CapabilityThresholdOperator(BaseOperator):
    """
    [220 ~ 390 ms] Late counter-modulation from external/hidden leverage.

    Key realism rule: un-internalized resources (`leverage_internalized < 0.5`) CANNOT stop
    the 0~200ms flinch; they only arrive late (~320ms) as a counter-pull.
    """

    name = "CapabilityThresholdOp"
    nominal_t_ms = 320

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        if ctx.stimulus.window_ms < 250:
            return ctx

        cap = ctx.agent.capability
        if cap.external_leverage <= 0.05 and cap.embodied_skill <= 0.15:
            return ctx

        # External leverage enters late; internalized leverage steadies faster
        late_pull = clamp01(cap.external_leverage * (0.45 + 0.55 * clamp01(cap.leverage_internalized)))
        embodied_anchor = clamp01(cap.embodied_skill * 0.45)
        pull = clamp01(max(late_pull, embodied_anchor))
        ctx.stabilization_pull = pull

        if ctx.raw_surge > 0.05 and pull > 0.1:
            # Late stabilization softens panic/dread slightly, without erasing the earlier somatic hit
            ctx.next_emotion.ease = clamp01(ctx.next_emotion.ease + pull * 0.28)
            ctx.next_emotion.dread = clamp01(ctx.next_emotion.dread - pull * 0.22)
            note = (
                "底牌/资源虽厚但未完全肌肉化，滞后至本窗才产生半拍回稳拉力"
                if cap.external_leverage > 0.4 and cap.leverage_internalized < 0.45
                else "固有底气与可用筹码提供稳定对冲"
            )
            ctx.pulses.append(
                ReflexPulse(
                    t_ms=min(ctx.stimulus.window_ms, self.nominal_t_ms),
                    operator=self.name,
                    phase="能力与底牌滞后调制",
                    channel="stabilization",
                    delta=-pull,
                    conscious=False,
                    summary=f"{note}（回稳拉力={pull:.2f}）",
                )
            )
        return ctx


class AutoMaskSuppressionOperator(BaseOperator):
    """
    [260 ~ 470 ms] Pre-conscious automatic social-masking reflex & collision leakage.

    Social masking itself is a conditioned habit (`suppression_gain * social_exposure`).
    When a strong raw surge collides with strong automatic suppression inside <500ms,
    visible expression flattens (`surface_disturbance` drops), while sub-second
    micro-leakages pop out (`collision_intensity`).
    """

    name = "AutoMaskSuppressionOp"
    nominal_t_ms = 410

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        mask = ctx.agent.mask
        stim = ctx.stimulus

        # If time window is severely compressed (e.g., <240ms blitz), the mask reflex has NO time to engage!
        if stim.window_ms < 240:
            ctx.suppression_force = 0.0
            ctx.surface_disturbance = ctx.raw_surge
            ctx.collision_intensity = 0.0
            ctx.micro_leakages = list(ctx.somatic_tags[:2])
            ctx.surface_behavior = "时间窗过短，社交压制来不及启动，原始生理惊跳直接外露"
            ctx.pulses.append(
                ReflexPulse(
                    t_ms=stim.window_ms,
                    operator=self.name,
                    phase="压制未及启动",
                    channel="surface",
                    delta=ctx.surface_disturbance,
                    conscious=False,
                    summary=f"窗口仅 {stim.window_ms}ms，压制反射截断，惊跳直接泄露（外显={ctx.surface_disturbance:.2f}）",
                )
            )
            return ctx

        # Suppression scales with social exposure and late stabilization
        social_scale = 0.35 + 0.65 * clamp01(stim.social_exposure) * clamp01(mask.social_sensitivity)
        supp_force = clamp01(mask.suppression_gain * social_scale + ctx.stabilization_pull * 0.22)
        ctx.suppression_force = supp_force

        # Residual surge after late capability stabilization
        effective_surge = clamp01(ctx.raw_surge - ctx.stabilization_pull * 0.32)
        ctx.collision_intensity = clamp01(min(effective_surge, supp_force) * 1.15)
        ctx.surface_disturbance = clamp01(effective_surge * (1.0 - supp_force * 0.82))

        # Calibrated stochastic pulse-diffusion sample (Ulrich 2015 DMC + Hedge 2018 SSRT)
        top_arc = max(ctx.arc_activations, key=lambda pair: pair[1])[0] if ctx.arc_activations else None
        tau_ms = top_arc.pulse_tau_ms if top_arc else 79.0
        x0_bias = -12.0 * clamp01(ctx.agent.emotion.dread + ctx.agent.emotion.irritability)
        dmc = DMCParams(
            amp=round(6.0 + effective_surge * 14.0, 2),
            tau_ms=tau_ms,
            drift_c=round(0.40 + supp_force * 0.20, 3),
            boundary=57.5,
            sigma=4.1,
            t_nd_mean=295.0,
            t_nd_sd=24.0,
            x0_bias=round(x0_bias, 2),
            early_ctrl_ratio=mask.early_ctrl_ratio,
            mask_ramp_ms=mask.mask_ramp_ms,
            late_boost=round(ctx.stabilization_pull * 0.14, 3),
            late_onset_ms=mask.inhibition_onset_ms,
        )
        rng = random.Random(ctx.seed) if ctx.seed is not None else random.Random()
        rt_ms, slip_err = simulate_trial(dmc, congruent=(effective_surge < 0.15), rng=rng)
        ctx.trial_rt_ms = round(rt_ms, 2)
        ctx.reflex_slip = bool(slip_err == 1)
        ctx.dmc_params = {
            "amp": dmc.amp,
            "tau_ms": dmc.tau_ms,
            "drift_c": dmc.drift_c,
            "boundary": dmc.boundary,
            "x0_bias": dmc.x0_bias,
            "late_onset_ms": dmc.late_onset_ms,
        }
        if ctx.reflex_slip:
            ctx.surface_disturbance = clamp01(max(ctx.surface_disturbance, 0.55))

        # Determine leaked micro-glitches proportional to collision intensity
        leak_count = 0
        if ctx.collision_intensity >= 0.62:
            leak_count = 3
        elif ctx.collision_intensity >= 0.35:
            leak_count = 2
        elif ctx.collision_intensity >= 0.16 or ctx.surface_disturbance >= 0.2:
            leak_count = 1
        ctx.micro_leakages = list(mask.leakage_channels[:leak_count])

        if effective_surge < 0.15:
            ctx.surface_behavior = f"神态自若，{mask.surface_action_hint}"
        elif ctx.surface_disturbance <= 0.22:
            ctx.surface_behavior = f"表面几乎看不出异样，{mask.surface_action_hint}"
        else:
            ctx.surface_behavior = f"强行维持「{mask.name}」，但动作明显僵滞半拍"

        ctx.pulses.append(
            ReflexPulse(
                t_ms=min(stim.window_ms, self.nominal_t_ms),
                operator=self.name,
                phase="面具压制与反射对撞",
                channel="mask_collision",
                delta=ctx.collision_intensity,
                conscious=False,
                summary=(
                    f"自动压制力={supp_force:.2f} 按平外显扰动至 {ctx.surface_disturbance:.2f}；"
                    f"对撞强度={ctx.collision_intensity:.2f}，溢出={ctx.micro_leakages or ['无']}"
                ),
            )
        )
        return ctx


class ConsciousResidueProjector(BaseOperator):
    """
    [450 ~ 500 ms] Projects the tiny slice of sub-500ms activity that actually reaches
    conscious awareness — never an omniscient metacognitive essay.
    """

    name = "ConsciousResidueProjector"
    nominal_t_ms = 490

    def apply(self, ctx: ReflexContext) -> ReflexContext:
        if ctx.stimulus.window_ms < 220:
            ctx.conscious_awareness = 0.15
            ctx.post_500ms_residue = "还没来得及多想，身体已经先绷住了"
            return ctx

        if not ctx.arc_activations and ctx.raw_surge < 0.15:
            ctx.conscious_awareness = 0.08
            ctx.post_500ms_residue = "一切如常，没察觉任何波动"
            return ctx

        # Awareness rises only if raw surge breaks past masking OR arc leak probability is high
        max_leak = max((arc.awareness_leak_prob for arc, _ in ctx.arc_activations), default=0.2)
        breakthrough = max(0.0, ctx.raw_surge - ctx.suppression_force * 0.65)
        ctx.conscious_awareness = clamp01(max_leak * 0.65 + breakthrough * 0.65)

        top_arc = max(ctx.arc_activations, key=lambda pair: pair[1])[0] if ctx.arc_activations else None
        if ctx.conscious_awareness < 0.30:
            ctx.post_500ms_residue = "几乎没意识到自己刚才防备了一下，动作已顺着惯性继续往下走"
        elif ctx.conscious_awareness < 0.60:
            hint = top_arc.vague_intuition if top_arc else "莫名有点不对劲"
            ctx.post_500ms_residue = f"{hint}，但说不清缘由，注意力很快又被眼前惯常动作带走"
        else:
            hint = top_arc.vague_intuition if top_arc else "警铃大作"
            ctx.post_500ms_residue = f"{hint}，后背发紧的余感压都压不住"

        ctx.pulses.append(
            ReflexPulse(
                t_ms=min(ctx.stimulus.window_ms, self.nominal_t_ms),
                operator=self.name,
                phase="意识边界残余投影",
                channel="awareness",
                delta=ctx.conscious_awareness,
                conscious=ctx.conscious_awareness >= 0.45,
                summary=(
                    f"500ms 结算完毕：意识觉察度={ctx.conscious_awareness:.2f} -> 「{ctx.post_500ms_residue}」"
                ),
            )
        )
        return ctx
