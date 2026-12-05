"""Composable sub-500ms pre-conscious human reaction operators."""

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
    "build_default_pipeline",
    "trace_to_prompt_directives",
]
