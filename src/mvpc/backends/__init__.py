"""Backends package with lazy optional-backend imports.

Importing MVPC-X's core package must not load optional solver runtimes such as
Z3 or SymPy. Those dependencies are loaded only when the corresponding backend
is explicitly requested.
"""
from __future__ import annotations

from importlib import import_module
from typing import Any

_EXPORTS = {
    "VerificationBackend": ("mvpc.backends.base", "VerificationBackend"),
    "LeanBackend": ("mvpc.backends.lean", "LeanBackend"),
    "CoqBackend": ("mvpc.backends.coq", "CoqBackend"),
    "IsabelleBackend": ("mvpc.backends.isabelle", "IsabelleBackend"),
    "PythonBackend": ("mvpc.backends.python", "PythonBackend"),
    "GenericBackend": ("mvpc.backends.generic", "GenericBackend"),
    "BackendRegistry": ("mvpc.backends.registry", "BackendRegistry"),
    "get_default_registry": ("mvpc.backends.registry", "get_default_registry"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute_name = target
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
