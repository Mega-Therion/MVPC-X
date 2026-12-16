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
    native_results = {
        (actual, minimum): policy.meets_minimum(actual)
        for actual in TrustVerdict
        for minimum in TrustVerdict
    }
    # Exercise every pair against every possible minimum by changing the
    # manifest threshold and restoring the original object afterward.
    original = policy.minimum_verdict
    try:
        for minimum in TrustVerdict:
            policy.minimum_verdict = minimum
            for actual in TrustVerdict:
                assert policy.meets_minimum(actual) == (
                    list(TrustVerdict).index(actual) >= list(TrustVerdict).index(minimum)
                    if False else _python_rank(actual) >= _python_rank(minimum)
                )
    finally:
        policy.minimum_verdict = original

    monkeypatch.setattr(_native_hash, "_native", None)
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
