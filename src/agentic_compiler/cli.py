from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from agentic_compiler import (
    check_source,
    compile_source,
    emit_ir_source,
    run_ir_source,
    run_source,
    tokenize,
)
from agentic_compiler.errors import CompileError, Diagnostic

app = typer.Typer(help="Agentic Compiler: compile a tiny typed language to Python.")
console = Console()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def show(diagnostics: list[Diagnostic]) -> None:
    for diagnostic in diagnostics:
        console.print(diagnostic.render())


@app.command()
def check(file: Path) -> None:
    result = check_source(read(file), filename=str(file))
    if result.status == "failed":
        show(result.diagnostics)
        raise typer.Exit(1)
    console.print("OK")


@app.command()
def compile(file: Path, out: Path = typer.Option(..., "--out", "-o")) -> None:
    try:
        result = compile_source(read(file), filename=str(file))
    except CompileError as exc:
        show(exc.diagnostics)
        raise typer.Exit(1) from None
    if result.status == "failed":
        show(result.diagnostics)
        raise typer.Exit(1)
    out.write_text(result.python_source or "", encoding="utf-8")
    console.print(f"Wrote {out}")


@app.command()
def run(file: Path) -> None:
    result = run_source(read(file), filename=str(file))
    if result.stdout:
        console.print(result.stdout, end="")
    if result.status == "failed":
        show(result.diagnostics)
        raise typer.Exit(1)


@app.command()
def ir(file: Path) -> None:
    try:
        console.print(emit_ir_source(read(file), filename=str(file)), end="")
    except CompileError as exc:
        show(exc.diagnostics)
        raise typer.Exit(1) from None


@app.command("run-ir")
def run_ir_cmd(file: Path) -> None:
    result = run_ir_source(read(file), filename=str(file))
    if result.stdout:
        console.print(result.stdout, end="")
    if result.status == "failed":
        show(result.diagnostics)
        raise typer.Exit(1)


@app.command()
def tokens(file: Path) -> None:
    for token in tokenize(read(file)):
        console.print(f"{token.line}:{token.column} {token.kind.name} {token.lexeme!r}")


@app.command("ast")
def ast_cmd(file: Path) -> None:
    try:
        result = compile_source(read(file), filename=str(file))
    except CompileError as exc:
        show(exc.diagnostics)
        raise typer.Exit(1) from None
    console.print(repr(result.ast))


@app.command()
def repl() -> None:
    console.print("Agentic Compiler REPL. :quit to exit.")
    while True:
        line = typer.prompt("ag")
        if line in {":q", ":quit"}:
            break
        result = run_source(line)
        if result.stdout:
            console.print(result.stdout, end="")
        if result.status == "failed":
            show(result.diagnostics)
