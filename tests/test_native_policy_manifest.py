from __future__ import annotations

import pytest

from mvpc import _native_hash
from mvpc.policy_manifest import template_default, template_strict
from mvpc.trust_verdicts import TrustVerdict


def _require_native() -> None:
    if _native_hash._native is None:
        pytest.skip("native extension is built only in the EMC CI lane")


def test_native_policy_manifest_validation_matches_python_reference(monkeypatch):
    _require_native()
    policy = template_default()
    native_result = policy.validate()

    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.delenv("MVPC_REQUIRE_NATIVE", raising=False)
    python_result = policy.validate()
    assert native_result == python_result == []


def test_native_policy_manifest_invalid_field_order_and_warning(monkeypatch):
    _require_native()
    policy = template_strict()
    policy.policy_id = " "
    policy.version = ""
    policy.max_timeout_seconds = 0
    policy.max_memory_mb = 0
    policy.max_file_size_mb = 0
    policy.max_process_count = 0
    policy.allowed_backends = []
    policy.network_allowed = True

    native_result = policy.validate()
    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.delenv("MVPC_REQUIRE_NATIVE", raising=False)
    python_result = policy.validate()
    assert native_result == python_result
    assert native_result == [
        "policy_id is required",
        "version is required",
        "max_timeout_seconds must be > 0",
        "max_memory_mb must be > 0",
        "max_file_size_mb must be > 0",
        "max_process_count must be >= 1",
        "allowed_backends must not be empty",
        "warning: network_allowed=true weakens sandbox guarantees",
    ]


def test_native_trust_verdict_order_matches_python_reference(monkeypatch):
    _require_native()
    policy = template_default()
    # Exercise every pair against every possible minimum by changing the
    # manifest threshold and restoring the original object afterward.
    original = policy.minimum_verdict
    try:
        for minimum in TrustVerdict:
            policy.minimum_verdict = minimum
            for actual in TrustVerdict:
                assert policy.meets_minimum(actual) == (
                    _python_rank(actual) >= _python_rank(minimum)
                )
    finally:
        policy.minimum_verdict = original

    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.delenv("MVPC_REQUIRE_NATIVE", raising=False)
    for minimum in TrustVerdict:
        policy.minimum_verdict = minimum
        for actual in TrustVerdict:
            assert policy.meets_minimum(actual) == (
                _python_rank(actual) >= _python_rank(minimum)
            )


def _python_rank(verdict: TrustVerdict) -> int:
    order = [
        TrustVerdict.UNSAFE_TO_VERIFY,
        TrustVerdict.REJECTED,
        TrustVerdict.CONFLICTING_VERDICTS,
        TrustVerdict.INCONCLUSIVE,
        TrustVerdict.HUMAN_ATTESTED,
        TrustVerdict.EVIDENCE_SUPPORTED,
        TrustVerdict.EXECUTION_OBSERVED,
        TrustVerdict.COMPUTATION_VERIFIED,
        TrustVerdict.FORMALLY_CHECKED,
    ]
    return order.index(verdict)


def test_required_native_mode_fails_closed_when_extension_is_absent(monkeypatch):
    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.setenv("MVPC_REQUIRE_NATIVE", "true")
    with pytest.raises(RuntimeError, match="MVPC_REQUIRE_NATIVE"):
        template_default().validate()
    with pytest.raises(RuntimeError, match="MVPC_REQUIRE_NATIVE"):
        template_default().meets_minimum(TrustVerdict.EVIDENCE_SUPPORTED)
