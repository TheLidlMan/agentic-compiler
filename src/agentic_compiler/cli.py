"""Command-line interface for Agentic Compiler."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from agentic_compiler.compiler import AgenticCompiler, CompilerConfig
from agentic_compiler.models import CompileStatus

app = typer.Typer(help="Compile high-level agent goals into reviewable execution artifacts.")
console = Console()


@app.command()
def compile(
    goal: str = typer.Argument(..., help="High-level goal to compile."),
    project: str = typer.Option("agentic-project", "--project", "-p", help="Project name."),
    out: Path = typer.Option(
        Path("agentic-build"),
        "--out",
        "-o",
        help="Output directory.",
    ),
) -> None:
    """Compile a goal into PLAN.md, CHECKLIST.md, and AGENT_TASKS.yaml."""

    compiler = AgenticCompiler(CompilerConfig(project_name=project))
    result = compiler.compile(goal)
    if result.status != CompileStatus.PASSED:
        for diagnostic in result.diagnostics:
            console.print(f"[{diagnostic.severity}] {diagnostic.code}: {diagnostic.message}")
        raise typer.Exit(code=1)
    written = result.write_to(out)
    console.print(f"Compiled {project}: wrote {len(written)} artifacts to {out}")


@app.command()
def validate(
    path: Path = typer.Argument(..., help="Directory containing compiler artifacts."),
) -> None:
    """Validate a generated artifact bundle."""

    required = ["PLAN.md", "CHECKLIST.md", "AGENT_TASKS.yaml"]
    missing = [name for name in required if not (path / name).exists()]
    if missing:
        console.print(f"Invalid bundle. Missing: {', '.join(missing)}")
        raise typer.Exit(code=1)
    console.print(f"Bundle at {path} is valid")


if __name__ == "__main__":
    app()
