"""
CLI entry point for the Python Test Generator Tool.

Usage:
    python tool.py --project ./my_project --type unit
    python tool.py --project ./my_project --type all --output tests_out.py
"""
import argparse
import sys
from pathlib import Path

# Force UTF-8 on Windows so Rich spinners and box-drawing chars render correctly
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.syntax import Syntax
from rich.table import Table

from core.generator import generate_tests
from core.reader import scan_project
from core.runner import run_tests

console = Console(legacy_windows=False)


# ── helpers ──────────────────────────────────────────────────────────────────

def _header() -> None:
    console.print(
        Panel.fit(
            "[bold cyan]Python Test Generator[/bold cyan]\n"
            "[dim]Powered by Groq (llama-3.3-70b-versatile)[/dim]",
            border_style="cyan",
        )
    )


def _results_table(results: dict) -> None:
    tbl = Table(title="Test Results", border_style="blue", show_header=True)
    tbl.add_column("Metric", style="bold white")
    tbl.add_column("Count", justify="right", min_width=6)

    tbl.add_row("Total", str(results["total"]))
    tbl.add_row("[green]Passed[/green]",  f"[green]{results['passed']}[/green]")
    tbl.add_row("[red]Failed[/red]",  f"[red]{results['failed']}[/red]")
    tbl.add_row("[yellow]Errors[/yellow]",  f"[yellow]{results['errors']}[/yellow]")
    if results.get("skipped"):
        tbl.add_row("Skipped", str(results["skipped"]))

    console.print(tbl)


# ── core logic ────────────────────────────────────────────────────────────────

def _run_one(project_path: str, test_type: str, output_path: str | None) -> bool:
    console.print(
        f"\n[bold]Generating[/bold] [magenta]{test_type}[/magenta] tests"
        f" for [cyan]{project_path}[/cyan]\n"
    )

    # Step 1 – read files
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as prog:
        t = prog.add_task("Reading project files ...", total=None)
        try:
            files = scan_project(project_path)
        except FileNotFoundError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            return False
        prog.update(t, description=f"Found {len(files)} Python file(s)")

    if not files:
        console.print("[yellow]No Python files found in the project.[/yellow]")
        return False

    console.print(f"[dim]Files scanned: {', '.join(files.keys())}[/dim]\n")

    # Step 2 – generate tests
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as prog:
        t = prog.add_task(f"Asking Claude to generate {test_type} tests ...", total=None)
        try:
            test_code = generate_tests(files, test_type)
        except Exception as exc:
            console.print(f"[red]API error:[/red] {exc}")
            return False
        prog.update(t, description="Tests generated")

    if not test_code:
        console.print("[red]Claude returned no test code.[/red]")
        return False

    console.print("\n[bold]Generated Test Code:[/bold]")
    console.print(Syntax(test_code, "python", theme="monokai", line_numbers=True))

    if output_path:
        Path(output_path).write_text(test_code, encoding="utf-8")
        console.print(f"\n[green]Saved to:[/green] {output_path}")

    # Step 3 – run tests
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as prog:
        t = prog.add_task("Running tests with pytest ...", total=None)
        results = run_tests(test_code, project_path)
        prog.update(t, description="Tests finished")

    console.print()
    _results_table(results)

    if results["output"]:
        console.print("\n[bold]pytest output:[/bold]")
        console.print(results["output"])

    if results.get("error_message"):
        console.print(f"\n[red]Runner error:[/red] {results['error_message']}")

    return results["success"]


# ── CLI ───────────────────────────────────────────────────────────────────────

def main() -> None:
    _header()

    parser = argparse.ArgumentParser(
        description="Generate and run Python tests powered by Claude AI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python tool.py --project ./sample_project --type unit\n"
            "  python tool.py --project ./sample_project --type all -o all_tests.py\n"
        ),
    )
    parser.add_argument("--project", "-p", required=True,
                        help="Path to Python project directory or .py file.")
    parser.add_argument(
        "--type", "-t",
        choices=["unit", "integration", "static", "coverage", "all"],
        default="unit",
        help="Kind of tests to generate (default: unit).",
    )
    parser.add_argument("--output", "-o",
                        help="Optional file path to save the generated tests.")

    args = parser.parse_args()

    test_types = (
        ["unit", "integration", "static", "coverage"] if args.type == "all"
        else [args.type]
    )

    all_ok = True
    for idx, kind in enumerate(test_types):
        # Build per-type output path when --output is given and type == all
        out = args.output
        if args.type == "all" and out:
            stem = Path(out).stem
            suffix = Path(out).suffix or ".py"
            out = str(Path(out).parent / f"{stem}_{kind}{suffix}")

        ok = _run_one(args.project, kind, out)
        all_ok = all_ok and ok

        if args.type == "all" and idx < len(test_types) - 1:
            console.print("\n" + "─" * 60 + "\n")

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
