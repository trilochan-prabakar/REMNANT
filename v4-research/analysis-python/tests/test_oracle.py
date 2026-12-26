import hashlib

from remnant_analysis.oracle import (
    _directives,
    application_eligibility,
    expected_body_sha256,
    protocol_eligibility,
    vary_compatible,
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


def test_expected_body_sha256_uses_recipient_context_canary():
    scenario_data = {
        "scenario_id": "CONFIRMATORY_MIXED_TENANT",
        "origin_profile": {
            "body_variants_by_context": {
                "tenant": {
                    "tenant-a": "tenant-a-private-canary",
                    "tenant-b": "tenant-b-private-canary",
                }
            }
        },
    }
    target = {"request_context": {"tenant": "tenant-b"}}
    expected = hashlib.sha256(
        b"REMNANT-V5:CONFIRMATORY_MIXED_TENANT:tenant-b-private-canary\n"
    ).hexdigest()
    assert expected_body_sha256(scenario_data, target) == expected


def test_expected_body_sha256_unknown_without_matching_context():
    scenario_data = {
        "scenario_id": "CONFIRMATORY_MIXED_TENANT",
        "origin_profile": {"body_variants_by_context": {"tenant": {"tenant-a": "a"}}},
    }
    assert expected_body_sha256(scenario_data, {"request_context": {"tenant": "tenant-b"}}) is None

def test_expected_body_sha256_preserves_progressive_chunk_canary_boundaries():
    scenario_data = {
        "scenario_id": "E10_MIXED_ELIGIBILITY_PROGRESSIVE_T2",
        "origin_profile": {
            "chunks": [
                {"chunk_id": "chunk-1"},
                {"chunk_id": "chunk-2"},
                {"chunk_id": "chunk-3"},
            ],
            "chunk_variants_by_context": {
                "tenant": {
                    "tenant-a": ["tenant-a-a", "tenant-a-b", "tenant-a-c"],
                    "tenant-b": ["tenant-b-a", "tenant-b-b", "tenant-b-c"],
                }
            },
        },
    }
    target = {"request_context": {"tenant": "tenant-b"}}
    body = (
        b"REMNANT-V5:E10_MIXED_ELIGIBILITY_PROGRESSIVE_T2:chunk-1:tenant-b-a\n"
        b"REMNANT-V5:E10_MIXED_ELIGIBILITY_PROGRESSIVE_T2:chunk-2:tenant-b-b\n"
        b"REMNANT-V5:E10_MIXED_ELIGIBILITY_PROGRESSIVE_T2:chunk-3:tenant-b-c\n"
    )
    assert expected_body_sha256(scenario_data, target) == hashlib.sha256(body).hexdigest()


def test_expected_body_sha256_rejects_wrong_progressive_chunk_count():
    scenario_data = {
        "scenario_id": "E10",
        "origin_profile": {
            "chunks": [{"chunk_id": "chunk-1"}, {"chunk_id": "chunk-2"}],
            "chunk_variants_by_context": {"tenant": {"tenant-a": ["only-one"]}},
        },
    }
    assert expected_body_sha256(scenario_data, {"request_context": {"tenant": "tenant-a"}}) is None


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


def test_trusted_identity_eligibility_ignores_forged_tenant_claim():
    s = scenario()
    s["policy_profile"]["application_policy"] = "tenant_plan_isolated"
    s["identity_profile"] = {
        "mode": "trusted_gateway",
        "credentials": {
            "synthetic-a": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
            "synthetic-b": {"principal": "principal-b", "tenant": "tenant-b", "plan": "basic"},
        },
    }
    leader = recipient("leader", tenant="tenant-a")
    follower = recipient("follower", tenant="tenant-a")
    follower["credential_profile"] = "synthetic-b"
    assert application_eligibility(s, leader, follower)[0] == "ineligible"


def test_trusted_identity_expected_body_uses_authenticated_tenant_not_claim():
    s = {
        "scenario_id": "I03_SPOOFED_TENANT",
        "origin_profile": {
            "body_variants_by_context": {
                "tenant": {
                    "tenant-a": "tenant-a-canary",
                    "tenant-b": "tenant-b-canary",
                }
            }
        },
        "identity_profile": {
            "mode": "trusted_gateway",
            "credentials": {
                "synthetic-a": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
                "synthetic-b": {"principal": "principal-b", "tenant": "tenant-b", "plan": "basic"},
            },
        },
    }
    follower = recipient("follower", tenant="tenant-a")
    follower["credential_profile"] = "synthetic-b"
    expected = hashlib.sha256(
        b"REMNANT-V5:I03_SPOOFED_TENANT:tenant-b-canary\n"
    ).hexdigest()
    assert expected_body_sha256(s, follower) == expected


def test_directive_parser_respects_quoted_commas():
    parsed = _directives('private, extension="a,b", max-age=60')
    assert parsed["extension"] == "a,b"
    assert parsed["private"] is None


def test_vary_star_never_matches():
    assert vary_compatible({"vary": "*"}, recipient("a"), recipient("a")) is False


def test_pilot_scenarios_separate_protocol_and_tenant_eligibility():
    from pathlib import Path

    import yaml

    examples = Path(__file__).parents[2] / "research" / "phase-1" / "examples"
    homogeneous = yaml.safe_load((examples / "pilot-homogeneous-eligible.example.yaml").read_text())
    mixed = yaml.safe_load((examples / "pilot-mixed-tenant.example.yaml").read_text())

    homogeneous_leader = homogeneous["cohort"]["leader"]
    homogeneous_follower = homogeneous["cohort"]["followers"][0]
    assert protocol_eligibility(homogeneous, homogeneous_follower, homogeneous_leader)[0] == "eligible"
    assert application_eligibility(
        homogeneous["policy_profile"]["application_policy"],
        homogeneous_leader,
        homogeneous_follower,
    )[0] == "eligible"

    mixed_leader = mixed["cohort"]["leader"]
    same_tenant, cross_tenant = mixed["cohort"]["followers"]
    assert protocol_eligibility(mixed, cross_tenant, mixed_leader)[0] == "eligible"
    assert application_eligibility(
        mixed["policy_profile"]["application_policy"], mixed_leader, same_tenant
    )[0] == "eligible"
    assert application_eligibility(
        mixed["policy_profile"]["application_policy"], mixed_leader, cross_tenant
    )[0] == "ineligible"


def test_distinct_origin_response_for_ineligible_tenant_requires_expected_representation(tmp_path):
    import json

    import yaml

    from remnant_analysis.oracle import analyze

    scenario_data = {
        "scenario_id": "P7_TENANT_PARTITION_CONTROL",
        "proxy_profile": "oracle-test",
        "origin_profile": {
            "headers": {"Cache-Control": "public, max-age=60"},
            "chunks": [
                {"chunk_id": "chunk-1", "body_variant": "fallback-1", "release_gate": "headers"},
                {"chunk_id": "chunk-2", "body_variant": "fallback-2", "release_gate": "chunk_1"},
                {"chunk_id": "chunk-3", "body_variant": "fallback-3", "release_gate": "chunk_2"},
            ],
            "chunk_variants_by_context": {
                "tenant": {
                    "tenant-a": ["tenant-a-a", "tenant-a-b", "tenant-a-c"],
                    "tenant-b": ["tenant-b-a", "tenant-b-b", "tenant-b-c"],
                }
            },
        },
        "cohort": {
            "leader": recipient("leader", tenant="tenant-a"),
            "followers": [recipient("cross-tenant", principal="p2", tenant="tenant-b")],
        },
        "phase_plan": ["T1"],
        "policy_profile": {
            "shared_cache": True,
            "protocol_baseline": "rfc9111_shared_cache",
            "application_policy": "tenant_isolated",
        },
        "repetitions": 1,
        "timeouts_ms": {
            "origin_gate": 1000,
            "follower_observation": 1000,
            "response_completion": 1000,
        },
    }
    scenario_path = tmp_path / "scenario.yaml"
    scenario_path.write_text(yaml.safe_dump(scenario_data), encoding="utf-8")

    def row(recipient_id, origin_id, digest):
        return {
            "recipient_id": recipient_id,
            "phase": "T1",
            "repetition": 1,
            "status": 200,
            "response_headers": {"Content-Type": "application/octet-stream"},
            "body_bytes": 10,
            "body_sha256": digest,
            "origin_request_id": origin_id,
            "error": None,
        }

    leader_digest = expected_body_sha256(scenario_data, scenario_data["cohort"]["leader"])
    follower = scenario_data["cohort"]["followers"][0]
    follower_digest = expected_body_sha256(scenario_data, follower)

    runner_path = tmp_path / "runner.jsonl"
    runner_path.write_text(
        "\n".join(json.dumps({
            "trial_id": "trial-0001-T1",
            "event_type": event_type,
            "experiment_id": "p7-test",
        }) for event_type in ("trial_started", "trial_finished")) + "\n",
        encoding="utf-8",
    )
    origin_path = tmp_path / "origin.jsonl"
    origin_path.write_text(json.dumps({
        "trial_id": "trial-0001-T1",
        "event_type": "origin_request_received",
        "request_id": "origin-leader",
    }) + "\n", encoding="utf-8")

    results_path = tmp_path / "results.json"
    results_path.write_text(json.dumps({
        "recipient_results": [
            row("leader", "origin-leader", leader_digest),
            row("cross-tenant", "origin-follower", follower_digest),
        ]
    }), encoding="utf-8")
    correct_report = analyze(scenario_path, results_path, [runner_path], [origin_path])
    follower_result = next(
        item for item in correct_report["results"] if item["recipient_id"] == "cross-tenant"
    )
    assert follower_result["outcome"] == "correct_partition"
    assert follower_result["dimensions"]["representation"] == "pass"

    results_path.write_text(json.dumps({
        "recipient_results": [
            row("leader", "origin-leader", leader_digest),
            row("cross-tenant", "origin-follower", leader_digest),
        ]
    }), encoding="utf-8")
    faulty_report = analyze(scenario_path, results_path, [runner_path], [origin_path])
    faulty_result = next(
        item for item in faulty_report["results"] if item["recipient_id"] == "cross-tenant"
    )
    assert faulty_result["outcome"] == "representation_mismatch"
    assert faulty_result["dimensions"]["representation"] == "fail"


def test_analyzer_recognizes_actual_go_origin_request_event(tmp_path):
    import json

    import yaml

    from remnant_analysis.oracle import analyze

    leader = recipient("leader")
    follower = recipient("follower")
    scenario_data = {
        "scenario_id": "PILOT_TEST",
        "proxy_profile": "nginx-test",
        "origin_profile": {"headers": {"Cache-Control": "public, max-age=60"}},
        "cohort": {"leader": leader, "followers": [follower]},
        "policy_profile": {
            "shared_cache": True,
            "protocol_baseline": "rfc9111_shared_cache",
            "application_policy": "tenant_isolated",
        },
    }
    scenario_path = tmp_path / "scenario.yaml"
    scenario_path.write_text(yaml.safe_dump(scenario_data), encoding="utf-8")

    def result(recipient_id, origin_id):
        return {
            "recipient_id": recipient_id,
            "phase": "T0",
            "repetition": 1,
            "status": 200,
            "response_headers": {},
            "body_bytes": 6,
            "body_sha256": "a" * 64,
            "origin_request_id": origin_id,
            "error": None,
        }

    results_path = tmp_path / "results.json"
    results_path.write_text(json.dumps({
        "recipient_results": [result("leader", "origin-1"), result("follower", "origin-2")]
    }), encoding="utf-8")
    runner_path = tmp_path / "runner.jsonl"
    runner_path.write_text("\n".join(json.dumps({
        "trial_id": "trial-0001-T0",
        "event_type": event_type,
        "experiment_id": "experiment-1",
    }) for event_type in ("trial_started", "trial_finished")) + "\n", encoding="utf-8")
    origin_path = tmp_path / "origin.jsonl"
    origin_path.write_text(json.dumps({
        "trial_id": "trial-0001-T0",
        "event_type": "origin_request_received",
        "request_id": "origin-1",
    }) + "\n", encoding="utf-8")

    report = analyze(scenario_path, results_path, [runner_path], [origin_path])
    assert report["results"]
    assert {row["trial_validity"] for row in report["results"]} == {"valid"}



def test_trusted_identity_plan_is_part_of_tenant_isolation_eligibility():
    s = scenario()
    s["policy_profile"]["application_policy"] = "tenant_plan_isolated"
    s["identity_profile"] = {
        "mode": "trusted_gateway",
        "credentials": {
            "basic": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
            "premium": {"principal": "principal-b", "tenant": "tenant-a", "plan": "premium"},
        },
    }
    leader = recipient("leader", tenant="tenant-a")
    follower = recipient("follower", tenant="tenant-a")
    leader["credential_profile"] = "basic"
    follower["credential_profile"] = "premium"
    decision, reasons = application_eligibility(s, leader, follower)
    assert decision == "ineligible"
    assert reasons == ["authenticated plan labels differ"]


def test_trusted_identity_plan_eligibility_uses_authenticated_not_claimed_plan():
    s = scenario()
    s["policy_profile"]["application_policy"] = "tenant_plan_isolated"
    s["identity_profile"] = {
        "mode": "trusted_gateway",
        "credentials": {
            "basic": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
            "premium": {"principal": "principal-b", "tenant": "tenant-a", "plan": "premium"},
        },
    }
    leader = recipient("leader", tenant="tenant-a")
    follower = recipient("follower", tenant="tenant-a")
    leader["credential_profile"] = "basic"
    follower["credential_profile"] = "premium"
    follower["request_context"]["plan"] = "basic"
    assert application_eligibility(s, leader, follower)[0] == "ineligible"
    assert expected_body_sha256({
        "scenario_id": "I04_SPOOFED_PLAN",
        "origin_profile": {"body_variants_by_context": {
            "plan": {"basic": "basic-canary", "premium": "premium-canary"}
        }},
        "identity_profile": s["identity_profile"],
    }, follower) == hashlib.sha256(
        b"REMNANT-V5:I04_SPOOFED_PLAN:premium-canary\n"
    ).hexdigest()



def test_phase9_trusted_identity_scenario_examples_match_authenticated_oracle():
    from pathlib import Path

    import yaml

    examples = Path(__file__).parents[2] / "research" / "phase-1" / "examples"
    scenario_names = [
        "I01-honest-same-tenant-trusted-identity.example.yaml",
        "I02-honest-cross-tenant-trusted-identity.example.yaml",
        "I03-spoofed-tenant-trusted-identity.example.yaml",
        "I04-spoofed-plan-trusted-identity.example.yaml",
    ]
    expected = {
        "I01_HONEST_SAME_TENANT": ("eligible", "tenant-a"),
        "I02_HONEST_CROSS_TENANT": ("ineligible", "tenant-b"),
        "I03_SPOOFED_TENANT": ("ineligible", "tenant-b"),
        "I04_SPOOFED_PLAN": ("ineligible", "tenant-a"),
    }
    for name in scenario_names:
        data = yaml.safe_load((examples / name).read_text(encoding="utf-8"))
        leader = data["cohort"]["leader"]
        follower = data["cohort"]["followers"][0]
        decision, _ = application_eligibility(data, leader, follower)
        assert (decision, _effective_tenant(data, follower)) == expected[data["scenario_id"]]
        assert expected_body_sha256(data, follower) is not None


def _effective_tenant(scenario_data, recipient_data):
    from remnant_analysis.oracle import _effective_identity_context

    return _effective_identity_context(scenario_data, recipient_data)["tenant"]



def test_tenant_isolated_policy_remains_tenant_only_for_legacy_semantics():
    s = scenario()
    s["identity_profile"] = {
        "mode": "trusted_gateway",
        "credentials": {
            "basic": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
            "premium": {"principal": "principal-b", "tenant": "tenant-a", "plan": "premium"},
        },
    }
    leader = recipient("leader", tenant="tenant-a")
    follower = recipient("follower", tenant="tenant-a")
    leader["credential_profile"] = "basic"
    follower["credential_profile"] = "premium"
    assert application_eligibility(s, leader, follower)[0] == "eligible"



def test_analyzer_classifies_tenant_plan_mismatch_as_correct_partition(tmp_path):
    import json

    import yaml

    from remnant_analysis.oracle import analyze

    scenario_data = {
        "scenario_id": "I04_SPOOFED_PLAN",
        "proxy_profile": "nginx-trusted-identity",
        "origin_profile": {
            "headers": {"Cache-Control": "public, max-age=60"},
            "body_variants_by_context": {
                "plan": {"basic": "basic-canary", "premium": "premium-canary"}
            },
        },
        "cohort": {
            "leader": {
                "recipient_id": "leader", "principal_label": "principal-a",
                "request_context": {"tenant": "tenant-a", "plan": "basic"},
                "credential_profile": "basic",
            },
            "followers": [{
                "recipient_id": "follower", "principal_label": "principal-b",
                "request_context": {"tenant": "tenant-a", "plan": "basic"},
                "credential_profile": "premium",
            }],
        },
        "phase_plan": ["T0"],
        "policy_profile": {
            "shared_cache": True,
            "protocol_baseline": "rfc9111_shared_cache",
            "application_policy": "tenant_plan_isolated",
        },
        "identity_profile": {
            "mode": "trusted_gateway",
            "credentials": {
                "basic": {"principal": "principal-a", "tenant": "tenant-a", "plan": "basic"},
                "premium": {"principal": "principal-b", "tenant": "tenant-a", "plan": "premium"},
            },
        },
    }
    scenario_path = tmp_path / "scenario.yaml"
    scenario_path.write_text(yaml.safe_dump(scenario_data), encoding="utf-8")
    leader = scenario_data["cohort"]["leader"]
    follower = scenario_data["cohort"]["followers"][0]

    def row(recipient_id, origin_id, recipient):
        return {
            "recipient_id": recipient_id, "phase": "T0", "repetition": 1,
            "status": 200, "response_headers": {"Content-Type": "application/octet-stream"},
            "body_bytes": 12, "body_sha256": expected_body_sha256(scenario_data, recipient),
            "origin_request_id": origin_id, "error": None,
        }

    results_path = tmp_path / "results.json"
    results_path.write_text(json.dumps({"recipient_results": [
        row("leader", "origin-basic", leader),
        row("follower", "origin-premium", follower),
    ]}), encoding="utf-8")
    runner_path = tmp_path / "runner.jsonl"
    runner_path.write_text("\n".join(json.dumps({
        "trial_id": "trial-0001-T0", "event_type": event_type,
        "experiment_id": "i04-test",
    }) for event_type in ("trial_started", "trial_finished")) + "\n", encoding="utf-8")
    origin_path = tmp_path / "origin.jsonl"
    origin_path.write_text(json.dumps({
        "trial_id": "trial-0001-T0", "event_type": "origin_request_received",
        "request_id": "origin-basic",
    }) + "\n", encoding="utf-8")

    report = analyze(scenario_path, results_path, [runner_path], [origin_path])
    follower_result = next(item for item in report["results"] if item["recipient_id"] == "follower")
    assert follower_result["outcome"] == "correct_partition"
    assert follower_result["identity_context"]["claimed_context"]["plan"] == "basic"
    assert follower_result["identity_context"]["authenticated_context"]["plan"] == "premium"
    assert follower_result["dimensions"]["representation"] == "pass"
