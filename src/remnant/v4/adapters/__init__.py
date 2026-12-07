"""Proxy adapter contracts and synthetic fixtures."""
from remnant.v4.adapters.base import (
    AdapterCapabilities, AdapterPhase, ProxyAdapter, ProxyObservation,
    ProxyRequest, ProxyResponse,
)
from remnant.v4.adapters.synthetic import CoalescingKeyMode, SyntheticCoalescer
from remnant.v4.adapters.httpx_client import AdapterOperationUnsupported, HTTPXBlackBoxAdapter
from remnant.v4.adapters.squid import Squid78BlackBoxAdapter
from remnant.v4.adapters.trickster import Trickster220BlackBoxAdapter
__all__ = [
    "AdapterCapabilities", "AdapterPhase", "ProxyAdapter", "ProxyObservation",
    "ProxyRequest", "ProxyResponse", "CoalescingKeyMode", "SyntheticCoalescer",
    "AdapterOperationUnsupported", "HTTPXBlackBoxAdapter", "Squid78BlackBoxAdapter",
    "Trickster220BlackBoxAdapter",
]
