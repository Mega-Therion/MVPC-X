from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

from mvpc import hashing
from mvpc import _native_hash


def test_native_hashing_required_in_ci() -> None:
    if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
        assert _native_hash._native is not None


def test_native_and_python_hash_parity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    native = _native_hash._native
    if native is None:
        pytest.skip("native extension is built only in the EMC CI lane")

    content = "MVPC-X sovereign witness — Ω"
    native_content = hashing.hash_content(content)
    native_dict = hashing.hash_dict({"β": 2, "a": [1, True]})

    target = tmp_path / "multi-chunk.bin"
    target.write_bytes(b"Q" * (1024 * 1024 + 19))
    native_file = hashing.hash_file(str(target))

    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.delenv("MVPC_REQUIRE_NATIVE", raising=False)
    assert native_content == hashing.hash_content(content)
    assert native_dict == hashing.hash_dict({"β": 2, "a": [1, True]})
    assert native_file == hashing.hash_file(str(target))
    assert native_content == hashlib.sha256(content.encode("utf-8")).hexdigest()
