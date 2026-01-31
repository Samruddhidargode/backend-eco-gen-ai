"""Samplers package."""
from eco_gen_ai_sdk.samplers.base import BaseSampler, SampleResult
from eco_gen_ai_sdk.samplers.cpu import CPUSampler
from eco_gen_ai_sdk.samplers.gpu import GPUSampler
from eco_gen_ai_sdk.samplers.ram import RAMSampler

__all__ = [
    "BaseSampler",
    "SampleResult",
    "CPUSampler",
    "GPUSampler",
    "RAMSampler"
]
