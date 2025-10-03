from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from .gemini_client import ask_model


README_TEMPLATE = """# {name}

{summary}

## Features

- {features}

## Quick Start

```bash
# create env
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt  # or use pyproject

# run
python -m {module}
```

## Project Structure

{tree}

## License

MIT
"""


def _make_tree(root: Path, max_entries: int = 50) -> str:
    lines: List[str] = []
    base_len = len(root.parts)
    count = 0
    for p in sorted(root.rglob("*")):
        if count >= max_entries:
            lines.append("...")
            break
        rel = p.relative_to(root)
        indent = "  " * (len(p.parts) - base_len)
        lines.append(f"{indent}{rel}{'/' if p.is_dir() else ''}")
        count += 1
    return "\n".join(lines)


def generate_readme(root: Path, model: Optional[str] = None, overwrite: bool = False) -> Path:
    name = root.name

    # Build a brief summary using the model
    prompt = (
        "Summarize this project in 3-6 bullet points focused on purpose, tech stack, and how to run."
        " Keep it concise and friendly."
    )
    summary = ask_model(prompt, model=model)
    features = "\n- ".join(summary.splitlines()) if summary else "TBD"

    tree = _make_tree(root)
    readme = README_TEMPLATE.format(name=name, summary=summary, features=features, tree=tree, module=name.replace('-', '_'))

    out = root / "README.md"
    if out.exists() and not overwrite:
        # append
        out.write_text(out.read_text(encoding="utf-8", errors="ignore") + "\n\n" + readme, encoding="utf-8")
    else:
        out.write_text(readme, encoding="utf-8")
    return out


def add_docstrings(root: Path, model: Optional[str] = None, dry_run: bool = False) -> List[Path]:
    py_files = [p for p in root.rglob("*.py") if ".venv" not in p.parts and "__pycache__" not in p.parts]
    changed: List[Path] = []
    for p in py_files:
        text = p.read_text(encoding="utf-8", errors="ignore")
        prompt = (
            "Add or improve Python docstrings for the following module."
            " Keep style PEP 257, concise, with Args/Returns where helpful."
            " Return the full updated file content only.\n\n" + text
        )
        updated = ask_model(prompt, model=model)
        if not updated or len(updated) < len(text) * 0.8:  # sanity check to avoid destructive outputs
            continue
        if dry_run:
            changed.append(p)
        else:
            p.write_text(updated, encoding="utf-8")
            changed.append(p)
    return changed
