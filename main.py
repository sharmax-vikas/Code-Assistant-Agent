import argparse
import os
from pathlib import Path

# Lazy imports inside functions so that --help works even without deps installed


def _resolve_repo_path(path_str: str | None) -> Path:
    return Path(path_str or os.getcwd()).resolve()


def cmd_analyze(args: argparse.Namespace) -> None:
    from agent.repo_analyzer import analyze_repository, summarize_repository
    from rich.console import Console
    from rich.table import Table

    console = Console()
    repo_path = _resolve_repo_path(args.path)

    stats = analyze_repository(repo_path)

    table = Table(title=f"Repository Analysis • {repo_path}")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Files", str(stats["file_count"]))
    table.add_row("Total Lines", str(stats["total_lines"]))
    table.add_row("Languages", ", ".join(f"{k}:{v}" for k, v in stats["languages"].items()))
    table.add_row("Has Tests", "Yes" if stats["has_tests"] else "No")
    table.add_row("Top Files", ", ".join(stats["top_files"]))
    console.print(table)

    if args.summary:
        summary = summarize_repository(repo_path, model=args.model, max_chars=args.max_chars)
        console.rule("Model Summary")
        console.print(summary)


def cmd_generate(args: argparse.Namespace) -> None:
    from agent.gemini_client import generate_code
    code = generate_code(prompt=args.prompt, language=args.language, model=args.model)
    print(code)


def cmd_test(args: argparse.Namespace) -> None:
    from agent.test_runner import run_tests
    from rich.console import Console

    console = Console()
    repo_path = _resolve_repo_path(args.path)
    result = run_tests(repo_path, model=args.model if args.explain else None)

    console.rule("Test Output")
    console.print(result.output)
    console.rule("Summary")
    console.print(f"Exit Code: {result.returncode}")
    if result.explanation:
        console.rule("AI Explanation")
        console.print(result.explanation)


def cmd_docs(args: argparse.Namespace) -> None:
    from agent.docs_generator import generate_readme, add_docstrings
    repo_path = _resolve_repo_path(args.path)

    if args.mode == "readme":
        out_path = generate_readme(repo_path, model=args.model, overwrite=args.overwrite)
        print(f"README generated at: {out_path}")
    elif args.mode == "docstrings":
        changed = add_docstrings(repo_path, model=args.model, dry_run=args.dry_run)
        print(f"Docstrings {'previewed' if args.dry_run else 'added'} in {len(changed)} files")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="code-assistant-agent",
        description="Code Assistant Agent powered by Gemini: analyze repos, generate code, run tests, and write docs.",
    )
    parser.add_argument("--model", default=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"), help="Gemini model to use")

    sub = parser.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="Analyze a repository and optionally summarize with the model")
    p_an.add_argument("--path", default=".", help="Path to the repository")
    p_an.add_argument("--summary", action="store_true", help="Ask the model to summarize the repo")
    p_an.add_argument("--max-chars", type=int, default=12000, help="Max characters of code/README to send to the model for summary")
    p_an.add_argument("--model", help="Gemini model to use (overrides global)")
    p_an.set_defaults(func=cmd_analyze)

    p_gen = sub.add_parser("generate", help="Generate a code snippet from a prompt")
    p_gen.add_argument("prompt", help="What to build")
    p_gen.add_argument("--language", default=None, help="Target language, e.g., python, js")
    p_gen.add_argument("--model", help="Gemini model to use (overrides global)")
    p_gen.set_defaults(func=cmd_generate)

    p_test = sub.add_parser("test", help="Run tests and optionally explain failures")
    p_test.add_argument("--path", default=".", help="Path to the repository")
    p_test.add_argument("--explain", action="store_true", help="Use the model to explain failures and suggest fixes")
    p_test.add_argument("--model", help="Gemini model to use (overrides global)")
    p_test.set_defaults(func=cmd_test)

    p_docs = sub.add_parser("docs", help="Generate or improve documentation")
    p_docs.add_argument("mode", choices=["readme", "docstrings"], help="What to generate")
    p_docs.add_argument("--path", default=".", help="Path to the repository")
    p_docs.add_argument("--overwrite", action="store_true", help="Overwrite existing README.md when mode=readme")
    p_docs.add_argument("--dry-run", action="store_true", help="Preview docstring changes without modifying files")
    p_docs.add_argument("--model", help="Gemini model to use (overrides global)")
    p_docs.set_defaults(func=cmd_docs)

    def cmd_models(_: argparse.Namespace) -> None:
        from agent.gemini_client import list_available_models
        from rich.console import Console
        from rich.table import Table

        console = Console()
        rows = list_available_models()
        table = Table(title="Available Gemini Models")
        table.add_column("Name")
        table.add_column("Methods")
        for r in rows:
            table.add_row(r["name"], ", ".join(r.get("methods", [])))
        console.print(table)

    p_models = sub.add_parser("models", help="List available Gemini models and methods")
    p_models.set_defaults(func=cmd_models)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
