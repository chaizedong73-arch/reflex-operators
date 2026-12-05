"""Composable pipeline runner for sub-500ms reflex operators."""

from __future__ import annotations

from .models import AgentProfile, ReflexContext, ReflexTrace, StimulusEvent
from .operators import (
    AutoMaskSuppressionOperator,
    BaseOperator,
    CapabilityThresholdOperator,
    ConsciousResidueProjector,
    EmotionReflexCollisionOperator,
    GeneralizedStimulusOperator,
    SomaticIgnitionOperator,
)


class ReflexPipeline:
    """Executes an ordered sequence of reflex operators within <=500ms."""

    def __init__(self, operators: list[BaseOperator]):
        self.operators = list(operators)

    def run(self, agent: AgentProfile, stimulus: StimulusEvent, seed: int | None = 42) -> ReflexTrace:
        ctx = ReflexContext(agent=agent, stimulus=stimulus, seed=seed)
        for op in self.operators:
            ctx = op(ctx)

        return ReflexTrace(
            agent_id=agent.agent_id,
            stimulus_label=stimulus.label,
            window_ms=stimulus.window_ms,
            pulses=ctx.pulses,
            triggered_arcs=[arc.name for arc, _ in ctx.arc_activations],
            peak_internal_surge=ctx.raw_surge,
            surface_disturbance=ctx.surface_disturbance,
            collision_intensity=ctx.collision_intensity,
            attention_narrowing=ctx.attention_narrowing,
            micro_leakages=ctx.micro_leakages,
            surface_behavior=ctx.surface_behavior,
            conscious_awareness=ctx.conscious_awareness,
            post_500ms_residue=ctx.post_500ms_residue,
            next_body=ctx.next_body,
            next_emotion=ctx.next_emotion,
            trial_rt_ms=ctx.trial_rt_ms,
            reflex_slip=ctx.reflex_slip,
            dmc_params=ctx.dmc_params,
        )


def build_default_pipeline() -> ReflexPipeline:
    """Return the standard 6-stage sub-500ms human reflex pipeline."""
    return ReflexPipeline(
        [
            GeneralizedStimulusOperator(),
            SomaticIgnitionOperator(),
            EmotionReflexCollisionOperator(),
            CapabilityThresholdOperator(),
            AutoMaskSuppressionOperator(),
            ConsciousResidueProjector(),
        ]
    )
