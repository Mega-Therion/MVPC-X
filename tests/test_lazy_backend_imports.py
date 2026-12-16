"""Core imports must not eagerly load optional formal solver runtimes."""

from __future__ import annotations

import subprocess
import sys


def test_importing_mvpc_core_does_not_load_optional_solver_modules() -> None:
    script = """
import sys
import mvpc
import mvpc.backends
import mvpc.backends.registry
assert 'z3' not in sys.modules, 'core import eagerly loaded optional Z3 runtime'
assert 'sympy' not in sys.modules, 'core import eagerly loaded optional SymPy runtime'
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_backend_symbols_remain_available_through_package_api() -> None:
    script = """
from mvpc.backends import BackendRegistry, VerificationBackend
assert BackendRegistry is not None
assert VerificationBackend is not None
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
