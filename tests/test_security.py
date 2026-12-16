"""System self-integrity and intake guards."""
import hashlib
import os

import pytest

from mvpc import _native_hash
from mvpc import security
from pathlib import Path

from mvpc.security import (
    IntegritySession,
    compute_system_fingerprint,
    validate_intake,
    hash_file,
    diff_system_fingerprints,
)


def test_system_fingerprint_stable():
    a = compute_system_fingerprint()
    b = compute_system_fingerprint()
    assert a["system_fingerprint"] == b["system_fingerprint"]
    assert a["file_count"] > 0
    assert len(a["system_fingerprint"]) == 64



def test_system_fingerprint_uses_native_file_and_root_hashes_when_available(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    if _native_hash._native is None:
        pytest.skip("native extension is built only in the EMC CI lane")

    root = tmp_path / "mvpc-package"
    root.mkdir()
    (root / "b.py").write_text("BETA = 2\n", encoding="utf-8")
    (root / "a.py").write_text("ALPHA = 1\n", encoding="utf-8")
    native_file_hash = _native_hash.sha256_file
    native_bytes_hash = _native_hash.sha256_bytes
    file_calls = []
    bytes_calls = []

    def record_file(path: str) -> str:
        file_calls.append(path)
        return native_file_hash(path)

    def record_bytes(data: bytes) -> str:
        bytes_calls.append(data)
        return native_bytes_hash(data)

    monkeypatch.setattr(_native_hash, "sha256_file", record_file)
    monkeypatch.setattr(_native_hash, "sha256_bytes", record_bytes)
    monkeypatch.setenv("MVPC_REQUIRE_NATIVE", "true")
    result = compute_system_fingerprint(root)

    expected_files = [
        {"path": "a.py", "sha256": hashlib.sha256(b"ALPHA = 1\n").hexdigest()},
        {"path": "b.py", "sha256": hashlib.sha256(b"BETA = 2\n").hexdigest()},
    ]
    expected_root = hashlib.sha256(
        ("\n".join(f"{item['path']}:{item['sha256']}" for item in expected_files) + "\n").encode("utf-8")
    ).hexdigest()

    assert result["files"] == expected_files
    assert result["system_fingerprint"] == expected_root
    assert len(file_calls) == 2
    assert bytes_calls == [
        ("\n".join(f"{item['path']}:{item['sha256']}" for item in expected_files) + "\n").encode("utf-8")
    ]


def test_system_hash_fallback_and_required_native_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    target = tmp_path / "fingerprint.py"
    target.write_bytes(b"fallback-hash")
    monkeypatch.setattr(_native_hash, "_native", None)
    monkeypatch.delenv("MVPC_REQUIRE_NATIVE", raising=False)
    assert security.hash_bytes(b"abc") == hashlib.sha256(b"abc").hexdigest()
    assert security.hash_file(target) == hashlib.sha256(b"fallback-hash").hexdigest()

    monkeypatch.setenv("MVPC_REQUIRE_NATIVE", "true")
    with pytest.raises(RuntimeError, match="native_hashing"):
        security.hash_bytes(b"abc")
    with pytest.raises(RuntimeError, match="native_hashing"):
        security.hash_file(target)

def test_integrity_session_roundtrip_no_artifact():
    s = IntegritySession.begin(None)
    assert s.check_mid() is True
    assert s.finalize() is True
    assert s.system_intact is True
    d = s.to_dict()
    assert d["system_ok_after"] is True


def test_integrity_session_artifact_stable(tmp_path: Path):
    p = tmp_path / "a.lean"
    p.write_text("theorem t : True := by trivial\n", encoding="utf-8")
    s = IntegritySession.begin(str(p))
    assert s.artifact_hash_before == hash_file(str(p))
    s.check_mid()
    assert s.finalize() is True
    assert s.artifact_ok is True


def test_artifact_mutation_detected(tmp_path: Path):
    p = tmp_path / "a.lean"
    p.write_text("theorem t : True := by trivial\n", encoding="utf-8")
    s = IntegritySession.begin(str(p))
    p.write_text("theorem t : True := by sorry\n", encoding="utf-8")
    s.finalize()
    assert s.artifact_ok is False


def test_intake_rejects_missing():
    d = validate_intake("/no/such/path/mvpc_test_xyz")
    assert d.allowed is False


def test_intake_allows_normal_file(tmp_path: Path):
    p = tmp_path / "ok.lean"
    p.write_text("-- hi\n", encoding="utf-8")
    d = validate_intake(str(p))
    assert d.allowed is True


def test_intake_blocks_exe(tmp_path: Path):
    p = tmp_path / "evil.exe"
    p.write_bytes(b"MZ")
    d = validate_intake(str(p))
    assert d.allowed is False
    assert any("Blocked extension" in r for r in d.reasons)


def test_diff_fingerprints_detects_change():
    before = {
        "files": [{"path": "a.py", "sha256": "11"}, {"path": "b.py", "sha256": "22"}]
    }
    after = {
        "files": [{"path": "a.py", "sha256": "99"}, {"path": "b.py", "sha256": "22"}]
    }
    msgs = diff_system_fingerprints(before, after)
    assert any("MODIFIED a.py" in m for m in msgs)


def test_package_root_prefers_nuitka_integrity_source_bundle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import sys

    executable_dir = tmp_path / "mvpc-runtime"
    source_root = executable_dir / "mvpc_sources" / "mvpc"
    source_root.mkdir(parents=True)
    (source_root / "bundle.py").write_text("BUNDLED = True\\n", encoding="utf-8")
    executable = executable_dir / "mvpc"
    executable.write_bytes(b"ELF")
    monkeypatch.setattr(sys, "argv", [str(executable)])
    assert security.package_root() == source_root.resolve()
