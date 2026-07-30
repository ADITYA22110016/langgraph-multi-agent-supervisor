"""Sandboxed execution of LLM-generated code + tests.

Runs in a fresh temp directory via subprocess with a deliberately minimal
environment (no NVIDIA_API_KEY or anything else — this executes *untrusted*
LLM-generated code, unlike the other subprocess in this project's sibling
repo, which runs our own trusted MCP server) and a hard wall-clock timeout
as the circuit breaker against infinite loops.

This is process-level isolation, not a full OS sandbox: there's no network-
namespace isolation, so a determined adversarial payload could still attempt
network calls. That's an accepted, documented tradeoff for a local-only demo
— real multi-tenant/public use would need a container or gVisor-style
sandbox instead.
"""
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT = 10


@dataclass
class SandboxResult:
    passed: bool
    stdout: str
    stderr: str
    timed_out: bool
    returncode: int | None


def _minimal_env() -> dict[str, str]:
    return {"PATH": os.environ.get("PATH", "")}


def run_code_with_tests(code: str, tests: str, timeout: int = DEFAULT_TIMEOUT) -> SandboxResult:
    """Write `code` to solution.py and `tests` to test_solution.py in a fresh
    temp dir, then run pytest against them in a subprocess."""
    with tempfile.TemporaryDirectory(prefix="agent_sandbox_") as tmpdir:
        tmp_path = Path(tmpdir)
        (tmp_path / "solution.py").write_text(code)
        (tmp_path / "test_solution.py").write_text(tests)

        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "test_solution.py", "-q", "-p", "no:cacheprovider"],
                cwd=tmp_path,
                env=_minimal_env(),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return SandboxResult(
                passed=proc.returncode == 0,
                stdout=proc.stdout,
                stderr=proc.stderr,
                timed_out=False,
                returncode=proc.returncode,
            )
        except subprocess.TimeoutExpired as e:
            def _decode(x: str | bytes | None) -> str:
                return x.decode(errors="replace") if isinstance(x, bytes) else (x or "")

            return SandboxResult(
                passed=False,
                stdout=_decode(e.stdout),
                stderr=_decode(e.stderr) + "\n[sandbox] execution timed out",
                timed_out=True,
                returncode=None,
            )
