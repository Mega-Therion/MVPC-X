import hashlib
import json
import os

from mvpc import _native_hash


def _sha256_bytes(data: bytes) -> str:
    if _native_hash._native is not None:
        return _native_hash.sha256_bytes(data)
    if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
        raise RuntimeError("MVPC_REQUIRE_NATIVE is set but mvpc_native_hashing is unavailable")
    return hashlib.sha256(data).hexdigest()


def hash_content(content: str) -> str:
    """Hash UTF-8 string content using SHA-256."""
    return _sha256_bytes(content.encode("utf-8"))


def hash_file(path: str) -> str:
    """Hash a file using streaming native SHA-256 when installed."""
    if _native_hash._native is not None:
        return _native_hash.sha256_file(path)
    if os.environ.get("MVPC_REQUIRE_NATIVE", "false").lower() == "true":
        raise RuntimeError("MVPC_REQUIRE_NATIVE is set but mvpc_native_hashing is unavailable")
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def hash_dict(data: dict) -> str:
    """Hash a dictionary using the existing canonical Python JSON serialization."""
    encoded = json.dumps(data, sort_keys=True).encode("utf-8")
    return _sha256_bytes(encoded)


def verify_witness_hash(witness_dict: dict) -> bool:
    """Verify the witness hash matches the hash of its other contents."""
    if "witness_hash" not in witness_dict:
        return False
    provided_hash = witness_dict["witness_hash"]
    data = dict(witness_dict)
    del data["witness_hash"]
    computed_hash = hash_dict(data)
    return provided_hash == computed_hash
