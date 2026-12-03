"""V4 package-boundary smoke tests."""


def test_v4_namespace_imports_without_loading_legacy_modules():
    import remnant.v4

    assert remnant.v4.__all__ == []
