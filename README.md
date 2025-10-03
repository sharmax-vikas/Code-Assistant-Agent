Code Assistant Agent
====================

An all-in-one CLI agent powered by Google Gemini that can:

- Analyze code repositories
- Generate code snippets
- Run tests and explain failures
- Create documentation (README, docstrings)

Prerequisites
-------------

- Python 3.12+
- A Gemini API key in a `.env` file (GEMINI_API_KEY=...) in the project root

Installation
------------

1. Create and activate a virtual environment
2. Install dependencies
3. Run the CLI

Quick start
-----------

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .

# Show help
code-assistant-agent --help
```

Commands
--------

- Analyze a repository:

  ```powershell
  code-assistant-agent analyze --path . --summary
  ```

- Generate code from a prompt:

  ```powershell
  code-assistant-agent generate "Write a Python function to fibonacci(n) with memoization" --language python
  ```

- Run tests and explain failures:

  ```powershell
  code-assistant-agent test --path . --explain
  ```

- Generate docs:

  ```powershell
  # Create/overwrite README from model summary
  code-assistant-agent docs readme --path . --overwrite

  # Add or improve Python docstrings (dry run)
  code-assistant-agent docs docstrings --path . --dry-run
  ```

Configuration
-------------

Environment variables (in `.env`):

- `GEMINI_API_KEY`: Your Google Gemini API key. Alternatively, `GOOGLE_API_KEY` works.
- `GEMINI_MODEL` (optional): Defaults to `gemini-1.5-flash`.

Notes
-----

- For large repos, the summary uses a trimmed context to stay within token limits.
- The test runner tries `pytest` first, then falls back to `unittest`.
- Docstring updates perform a minimal sanity check; use `--dry-run` to preview changes.

License
-------

MIT
