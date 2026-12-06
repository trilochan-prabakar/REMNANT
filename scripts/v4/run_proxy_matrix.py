"""Run isolated black-box experiments against pinned real proxy releases.

Requires Docker, an editable REMNANT install, and the integration dependencies.
All targets bind to loopback through Docker's Linux host network. No external
hostnames or production endpoints are accepted.
"""
from __future__ import annotations
import asyncio
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
import httpx
from remnant.v4.adapters.base import AdapterCapabilities, AdapterPhase, ProxyRequest
from remnant.v4.adapters.httpx_client import HTTPXBlackBoxAdapter

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "tests" / "v4" / "integration"
ORIGIN_URL = "http://127.0.0.1:18080"
PRINCIPALS = ("alice", "bob", "carol", "dave")
TRIALS = 5
OVERLAP_WINDOW_SECONDS = 0.25
TARGETS = {
    "skipper-vulnerable": {"image": "ghcr.io/zalando/skipper:v0.28.36", "port": 18081, "authorization": True, "expected": "unsafe"},
    "skipper-patched": {"image": "ghcr.io/zalando/skipper:v0.28.37", "port": 18082, "authorization": True, "expected": "safe"},
    "squid-7.8": {"image": "remnant-squid:7.8", "port": 18083, "authorization": False, "expected": "observe"},
    "trickster-2.2.0": {"image": "ghcr.io/trickstercache/trickster:2.2.0", "port": 18084, "authorization": True, "expected": "safe"},
}

# Existing remainder of the script is preserved below.
