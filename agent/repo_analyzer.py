from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from collections import Counter
from typing import Dict, List

from .gemini_client import ask_model


CODE_GLOBS = [
    "**/*.py",
    "**/*.js",
    "**/*.ts",
    "**/*.tsx",
    "**/*.jsx",
    "**/*.java",
    "**/*.go",
    "**/*.rs",
    "**/*.cpp",
    "**/*.cc",
    "**/*.c",
    "**/*.cs",
    "**/*.rb",
    "**/*.php",
    "**/*.swift",
    "**/*.kt",
    "**/*.scala",
    "**/*.md",
    "**/*.yml",
    "**/*.yaml",
    "**/*.toml",
    "**/*.json",
]

IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}


def _iter_files(root: Path) -> List[Path]:
    files: List[Path] = []
    for pattern in CODE_GLOBS:
        for p in root.glob(pattern):
            if any(part in IGNORE_DIRS for part in p.parts):
                continue
            if p.is_file():
                files.append(p)
    # de-duplicate
    seen = set()
    uniq = []
    for f in files:
        if f not in seen:
            uniq.append(f)
            seen.add(f)
    return uniq


def analyze_repository(root: Path) -> Dict:
    files = _iter_files(root)
    total_lines = 0
    lang_counts: Counter[str] = Counter()
    test_present = False

    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        total_lines += text.count("\n") + 1 if text else 0
        ext = f.suffix.lower().lstrip(".") or "unknown"
        lang_counts[ext] += 1
        if any(
            [
                f.name.startswith("test_"),
                f.name.endswith("_test.py"),
                "tests" in f.parts,
                "__tests__" in f.parts,
            ]
        ):
            test_present = True

    top_files = [
        str(p.relative_to(root))
        for p in sorted(files, key=lambda p: p.stat().st_size if p.exists() else 0, reverse=True)[:5]
    ]

    return {
        "file_count": len(files),
        "total_lines": total_lines,
        "languages": dict(lang_counts.most_common(10)),
        "has_tests": test_present,
        "top_files": top_files,
    }


def summarize_repository(root: Path, model: str | None = None, max_chars: int = 12000) -> str:
    """
    Build a trimmed context from README and key files, then ask the model for a summary.
    """
    parts: list[str] = []
    readme = root / "README.md"
    if readme.exists():
        parts.append("# README.md\n" + readme.read_text(encoding="utf-8", errors="ignore"))

    # include top-level package manifests
    for name in ["pyproject.toml", "package.json", "requirements.txt"]:
        p = root / name
        if p.exists():
            parts.append(f"# {name}\n" + p.read_text(encoding="utf-8", errors="ignore"))

    # include a few largest source files
    files = [
        p for p in _iter_files(root)
        if p.suffix.lower() not in {".md", ".yml", ".yaml", ".json", ".toml"}
    ]
    for p in sorted(files, key=lambda p: p.stat().st_size if p.exists() else 0, reverse=True)[:3]:
        try:
            parts.append(f"# {p.relative_to(root)}\n" + p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            pass

    combined = "\n\n".join(parts)
    if len(combined) > max_chars:
        combined = combined[:max_chars]

    prompt = (
        "You are a senior engineer. Summarize the following repository for a newcomer: goals, main components, build/run, and tests.\n"
        "Provide potential risks and TODOs.\n\n" + combined
    )
    return ask_model(prompt, model=model)
