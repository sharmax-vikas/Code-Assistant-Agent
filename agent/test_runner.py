from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .gemini_client import ask_model


@dataclass
class TestResult:
    returncode: int
    output: str
    explanation: Optional[str] = None


def _run_pytests(repo: Path) -> subprocess.CompletedProcess[str]:
    # Try common invocations cross-platform
    candidates = [
        ["pytest", "-q"],
        ["python", "-m", "pytest", "-q"],
        ["py", "-m", "pytest", "-q"],  # Windows launcher
    ]
    last_exc: Optional[Exception] = None
    for cmd in candidates:
        try:
            return subprocess.run(
                cmd,
                cwd=str(repo),
                capture_output=True,
                text=True,
                shell=False,
                timeout=600,
            )
        except FileNotFoundError as e:
            last_exc = e
            continue
    if last_exc:
        # Mimic a CompletedProcess with error in stderr
        return subprocess.CompletedProcess(args=candidates[-1], returncode=127, stdout="", stderr=str(last_exc))
    return subprocess.CompletedProcess(args=candidates[-1], returncode=1, stdout="", stderr="pytest failed")


def _run_unittest(repo: Path) -> subprocess.CompletedProcess[str]:
    candidates = [
        ["python", "-m", "unittest", "discover"],
        ["py", "-m", "unittest", "discover"],
    ]
    last_exc: Optional[Exception] = None
    for cmd in candidates:
        try:
            return subprocess.run(
                cmd,
                cwd=str(repo),
                capture_output=True,
                text=True,
                shell=False,
                timeout=600,
            )
        except FileNotFoundError as e:
            last_exc = e
            continue
    if last_exc:
        return subprocess.CompletedProcess(args=candidates[-1], returncode=127, stdout="", stderr=str(last_exc))
    return subprocess.CompletedProcess(args=candidates[-1], returncode=1, stdout="", stderr="unittest failed")


def run_tests(repo: Path, model: Optional[str] = None) -> TestResult:
    # Try pytest first, fallback to unittest
    proc = _run_pytests(repo)
    if proc.returncode != 0:
        stderr = (proc.stderr or "").lower()
        if any(k in stderr for k in ["not found", "'pytest' is not recognized", "no module named pytest"]):
            proc = _run_unittest(repo)

    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    explanation = None
    if proc.returncode != 0 and model:
        prompt = (
            "You are a test failure triage assistant. Analyze the test output and suggest exact code-level fixes."
            "If stack traces reference filenames/lines, propose specific patches.\n\n" + output
        )
        explanation = ask_model(prompt, model=model)

    return TestResult(returncode=proc.returncode, output=output, explanation=explanation)
