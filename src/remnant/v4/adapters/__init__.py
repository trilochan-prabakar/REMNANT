"""Proxy adapter contracts and synthetic fixtures."""
from remnant.v4.adapters.base import (
    AdapterCapabilities, AdapterPhase, ProxyAdapter, ProxyObservation,
    ProxyRequest, ProxyResponse,
)
from remnant.v4.adapters.synthetic import CoalescingKeyMode, SyntheticCoalescer
__all__ = [
    "AdapterCapabilities", "AdapterPhase", "ProxyAdapter", "ProxyObservation",
    "ProxyRequest", "ProxyResponse", "CoalescingKeyMode", "SyntheticCoalescer",
]
