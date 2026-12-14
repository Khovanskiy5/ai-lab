"""Опыты над локальной моделью без собственного состояния подключения."""

from types import MappingProxyType

from llm_trace.circuit_lab import circuit_lab
from llm_trace.context_lab import context_lab
from llm_trace.facts_lab import facts_lab
from llm_trace.feature_lab import feature_lab
from llm_trace.generation_lab import generation_lab
from llm_trace.profile_lab import profile_lab

STUDIES = MappingProxyType(
    {
        "circuits": circuit_lab,
        "context": context_lab,
        "facts": facts_lab,
        "features": feature_lab,
        "generation": generation_lab,
        "profiling": profile_lab,
    }
)
