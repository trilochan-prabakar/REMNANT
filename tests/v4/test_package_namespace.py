"""V4 package-boundary and public API smoke tests."""


def test_v4_namespace_exports_phase_one_primitives():
    import remnant.v4

    assert set(remnant.v4.__all__) == {
        "AsyncBarrier",
        "AdapterCapabilities",
        "AdapterPhase",
        "ProxyAdapter",
        "ProxyObservation",
        "ProxyRequest",
        "ProxyResponse",
        "DiscoveryResult",
        "IdentityDimension",
        "IdentityDimensionLocation",
        "IdentityDiscoveryEngine",
        "ProbeRequest",
        "ProbeResponse",
        "ResponseFingerprint",
        "CoalescingKeyMode",
        "SyntheticCoalescer",
        "AuthDecision",
        "AuthDecisionStatus",
        "AuthStateController",
        "AuthenticationResultState",
        "CredentialState",
        "CohortBarrier",
        "CohortSnapshot",
        "PhaseScheduler",
        "BarrierAborted",
        "BarrierAlreadyReleased",
        "BarrierNotReached",
        "ConfigFormatError",
        "PrincipalConfig",
        "V4ConfigLoader",
        "V4ExperimentConfig",
        "EventJournal",
        "V4EvidenceStore",
        "EventType",
        "ExperimentEvent",
        "OracleClassification",
        "RecipientDecision",
        "evaluate_recipient",
        "OriginLab",
        "OriginObservation",
    }
    assert remnant.v4.OriginLab is not None
