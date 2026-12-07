"""Tests for proxy adapter contracts and honest capability declarations."""
import pytest

from remnant.v4.adapters.base import (
    AdapterCapabilities,
    AdapterPhase,
    ProxyRequest,
    ProxyResponse,
)


def test_adapter_capabilities_can_declare_only_observable_phases():
    capabilities = AdapterCapabilities(
        adapter_name="test-proxy",
        version="1.2.3",
        supported_phases=(
            AdapterPhase.UPSTREAM_REQUEST_OBSERVED,
            AdapterPhase.RESPONSE_HEADERS,
        ),
        response_mode="buffered",
        notes=("upstream observation comes from a controlled origin log",),
    )
    assert AdapterPhase.BODY_STREAMING not in capabilities.supported_phases


def test_duplicate_or_unknown_phases_are_rejected():
    with pytest.raises(ValueError, match="duplicates"):
        AdapterCapabilities(
            "test-proxy",
            "1.0",
            (AdapterPhase.RESPONSE_HEADERS, AdapterPhase.RESPONSE_HEADERS),
            "buffered",
        )
    with pytest.raises(TypeError):
        AdapterCapabilities("test-proxy", "1.0", ("response_headers",), "buffered")


def test_proxy_request_requires_origin_form_path_and_string_headers():
    with pytest.raises(ValueError, match="origin-form"):
        ProxyRequest("r1", "GET", "http://example.test/resource")
    with pytest.raises(TypeError, match="string"):
        ProxyRequest("r1", "GET", "/resource", headers={"X-Test": 1})


def test_proxy_response_validates_status_and_body():
    response = ProxyResponse("r1", 200, {"content-type": "text/plain"}, b"ok", 0.01)
    assert response.status_code == 200
    with pytest.raises(ValueError, match="HTTP status"):
        ProxyResponse("r1", 99, {}, b"", 0.0)
