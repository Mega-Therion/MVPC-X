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
