"""Optional Rust-native SHA-256 backend for MVPC-X."""
from __future__ import annotations

import os

try:
    import mvpc_native_hashing as _native
except ImportError:
    _native = None


def sha256_bytes(data: bytes) -> str:
    if _native is None:
        if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
            raise RuntimeError("MVPC_REQUIRE_NATIVE is set but native hashing is unavailable")
        raise ImportError("mvpc_native_hashing is not installed")
    return str(_native.sha256_bytes(data))


def sha256_file(path: str) -> str:
    if _native is None:
        if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
            raise RuntimeError("MVPC_REQUIRE_NATIVE is set but native hashing is unavailable")
        raise ImportError("mvpc_native_hashing is not installed")
    return str(_native.sha256_file(path))


def validate_policy_manifest(
    policy_id: str,
    version: str,
    max_timeout_seconds: int,
    max_memory_mb: int,
    max_file_size_mb: int,
    max_process_count: int,
    allowed_backends: list[str],
    network_allowed: bool,
) -> list[str]:
    """Run the Rust policy-manifest field checks without changing their semantics."""
    if _native is None:
        if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
            raise RuntimeError("MVPC_REQUIRE_NATIVE is set but native policy validation is unavailable")
        raise ImportError("mvpc_native_hashing policy validation is not installed")
    return list(
        _native.validate_policy_manifest(
            policy_id,
            version,
            max_timeout_seconds,
            max_memory_mb,
            max_file_size_mb,
            max_process_count,
            allowed_backends,
            network_allowed,
        )
    )


def trust_verdict_meets_minimum(verdict: str, minimum_verdict: str) -> bool:
    """Run the canonical trust-verdict ordering predicate in Rust."""
    if _native is None:
        if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
            raise RuntimeError("MVPC_REQUIRE_NATIVE is set but native verdict comparison is unavailable")
        raise ImportError("mvpc_native_hashing trust-verdict comparison is not installed")
    return bool(_native.trust_verdict_meets_minimum(verdict, minimum_verdict))
