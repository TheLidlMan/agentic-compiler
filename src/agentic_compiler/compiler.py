from __future__ import annotations

import contextlib
import io
from dataclasses import dataclass, field
from typing import Literal

from agentic_compiler.codegen import emit
from agentic_compiler.errors import CompileError, Diagnostic
from agentic_compiler.lexer import tokenize
from agentic_compiler.parser import parse_tokens
from agentic_compiler.syntax import Program
from agentic_compiler.threeaddr import IRRunResult, emit_ir, run_ir
from agentic_compiler.typechecker import check_program

Status = Literal["passed", "failed"]


@dataclass
class CompileResult:
    status: Status
    python_source: str | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
    ast: Program | None = None


@dataclass
class RunResult:
    status: Status
    stdout: str = ""
    stderr: str = ""
    diagnostics: list[Diagnostic] = field(default_factory=list)


def parse_source(source: str) -> Program:
    return parse_tokens(tokenize(source))


def check_source(source: str, *, filename: str = "<string>") -> CompileResult:
    _ = filename
    try:
        program = parse_source(source)
    except CompileError as exc:
        return CompileResult("failed", diagnostics=exc.diagnostics)
    diagnostics = check_program(program)
    if diagnostics:
        return CompileResult("failed", diagnostics=diagnostics, ast=program)
    return CompileResult("passed", diagnostics=diagnostics, ast=program)


def compile_source(source: str, *, filename: str = "<string>") -> CompileResult:
    _ = filename
    program = parse_source(source)
    diagnostics = check_program(program)
    if diagnostics:
        return CompileResult("failed", diagnostics=diagnostics, ast=program)
    return CompileResult("passed", emit(program), [], program)


def run_source(source: str, *, filename: str = "<string>") -> RunResult:
    try:
        compiled = compile_source(source, filename=filename)
    except CompileError as exc:
        return RunResult("failed", diagnostics=exc.diagnostics)
    if compiled.status == "failed":
        return RunResult("failed", diagnostics=compiled.diagnostics)
    stdout = io.StringIO()
    safe_globals: dict[str, object] = {
        "__builtins__": {"print": print, "len": len, "str": str, "range": range, "list": list}
    }
    try:
        with contextlib.redirect_stdout(stdout):
            exec(compiled.python_source or "", safe_globals, safe_globals)
    except Exception as exc:  # pragma: no cover - defensive runtime wrapper
        return RunResult("failed", stdout.getvalue(), diagnostics=[Diagnostic("AC300", str(exc))])
    return RunResult("passed", stdout.getvalue())


def emit_ir_source(source: str, *, filename: str = "<string>") -> str:
    _ = filename
    program = parse_source(source)
    diagnostics = check_program(program)
    if diagnostics:
        raise CompileError(diagnostics)
    return emit_ir(program)


def run_ir_source(source: str, *, filename: str = "<string>") -> IRRunResult:
    try:
        ir_source = emit_ir_source(source, filename=filename)
    except CompileError as exc:
        return IRRunResult("failed", diagnostics=exc.diagnostics)
    return run_ir(ir_source)


class AgenticCompiler:
    def compile(self, source: str) -> CompileResult:
        return compile_source(source)
