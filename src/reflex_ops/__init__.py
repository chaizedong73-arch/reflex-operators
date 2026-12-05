"""Composable sub-500ms pre-conscious human reaction operators."""

from .dynamics import DMCParams, automatic_pulse, simulate_condition_batch, simulate_trial
from .models import (
    AgentProfile,
    BodyState,
    CapabilityProfile,
    ConditionedArc,
    EmotionState,
    MaskReflex,
    ReflexContext,
    ReflexPulse,
    ReflexTrace,
    StimulusEvent,
)
from .operators import (
    AutoMaskSuppressionOperator,
    BaseOperator,
    CapabilityThresholdOperator,
    ConsciousResidueProjector,
    EmotionReflexCollisionOperator,
    GeneralizedStimulusOperator,
    SomaticIgnitionOperator,
)
from .pipeline import ReflexPipeline, build_default_pipeline
from .prompt_adapter import trace_to_prompt_directives

__all__ = [
    "AgentProfile",
    "AutoMaskSuppressionOperator",
    "BaseOperator",
    "BodyState",
    "CapabilityProfile",
    "CapabilityThresholdOperator",
    "ConditionedArc",
    "ConsciousResidueProjector",
    "DMCParams",
    "EmotionReflexCollisionOperator",
    "EmotionState",
    "GeneralizedStimulusOperator",
    "MaskReflex",
    "ReflexContext",
    "ReflexPipeline",
    "ReflexPulse",
    "ReflexTrace",
    "SomaticIgnitionOperator",
    "StimulusEvent",
    "automatic_pulse",
    "build_default_pipeline",
    "simulate_condition_batch",
    "simulate_trial",
    "trace_to_prompt_directives",
]
