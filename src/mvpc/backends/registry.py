"""Registry for optional formal-verification backends.

The registry module itself is safe to import in lightweight CLI contexts.
Solver-specific modules (notably LeanBackend, which optionally imports Z3 and
SymPy) are imported only when a default registry is actually constructed.
"""
from __future__ import annotations

from typing import List

from mvpc.backends.base import VerificationBackend


class BackendRegistry:
    def __init__(self) -> None:
        self.backends: List[VerificationBackend] = []
        from mvpc.backends.generic import GenericBackend

        self.generic_backend = GenericBackend()

    def register(self, backend: VerificationBackend) -> None:
        self.backends.append(backend)

    def get_backend(self, path: str) -> VerificationBackend:
        for backend in self.backends:
            if backend.supports(path):
                return backend
        return self.generic_backend


def get_default_registry() -> BackendRegistry:
    # Keep heavyweight/optional solver imports behind explicit backend setup.
    from mvpc.backends.lean import LeanBackend
    from mvpc.backends.coq import CoqBackend
    from mvpc.backends.isabelle import IsabelleBackend
    from mvpc.backends.python import PythonBackend

    registry = BackendRegistry()
    registry.register(LeanBackend())
    registry.register(CoqBackend())
    registry.register(IsabelleBackend())
    registry.register(PythonBackend())
    return registry
