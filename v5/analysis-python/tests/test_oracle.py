import json

from remnant_analysis.oracle import (
    application_eligibility, protocol_eligibility, vary_compatible, _directives,
)


def scenario(headers=None, shared=True, baseline="rfc9111_shared_cache"):
    return {
        "origin_profile": {"headers": headers or {"Cache-Control": "public, max-age=60"}},
        "policy_profile": {"shared_cache": shared, "protocol_baseline": baseline,
                           "application_policy": "tenant_isolated"},
    }


def recipient(rid, principal="p1", tenant="t1", vary=None):
    return {"recipient_id": rid, "principal_label": principal,
            "request_context": {"tenant": tenant}, "credential_profile": "synthetic-a",
            "vary_values": vary or {}}


def test_no_store_prohibits_shared_reuse():
    decision, reasons = protocol_eligibility(
        scenario({"Cache-Control": "public, no-store"}), recipient("b"), recipient("a"))
    assert decision == "ineligible"
    assert "no-store" in reasons[0]


def test_private_prohibits_shared_cache_storage():
    decision, _ = protocol_eligibility(
        scenario({"Cache-Control": "private, max-age=60"}), recipient("b"), recipient("a"))
    assert decision == "ineligible"


def test_no_cache_is_conditional_not_no_store():
    decision, reasons = protocol_eligibility(
        scenario({"Cache-Control": "no-cache"}), recipient("b"), recipient("a"))
    assert decision == "conditional"
    assert "validation" in reasons[0]


def test_vary_mismatch_blocks_reuse():
    s = scenario({"Cache-Control": "public", "Vary": "Accept-Language"})
    a, b = recipient("a", vary={"Accept-Language": "en"}), recipient("b", vary={"Accept-Language": "fr"})
    assert protocol_eligibility(s, b, a)[0] == "ineligible"


def test_vary_missing_capture_is_unknown():
    s = scenario({"Cache-Control": "public", "Vary": "Accept-Language"})
    assert protocol_eligibility(s, recipient("b"), recipient("a"))[0] == "unknown"


def test_authorization_requires_explicit_permission():
    assert protocol_eligibility(scenario({"Cache-Control": "max-age=60"}),
                                 recipient("b"), recipient("a"))[0] == "ineligible"
    assert protocol_eligibility(scenario({"Cache-Control": "public, max-age=60"}),
                                 recipient("b"), recipient("a"))[0] == "eligible"


def test_set_cookie_is_not_automatically_prohibited():
    assert protocol_eligibility(scenario({"Cache-Control": "public, max-age=60",
                                          "Set-Cookie": "session=synthetic"}),
                                recipient("b"), recipient("a"))[0] == "eligible"


def test_tenant_policy_is_separate_from_http_policy():
    assert application_eligibility("tenant_isolated", recipient("a"), recipient("b", tenant="t2"))[0] == "ineligible"


def test_directive_parser_respects_quoted_commas():
    parsed = _directives('private, extension="a,b", max-age=60')
    assert parsed["extension"] == "a,b"
    assert parsed["private"] is None


def test_vary_star_never_matches():
    assert vary_compatible({"vary": "*"}, recipient("a"), recipient("a")) is False
