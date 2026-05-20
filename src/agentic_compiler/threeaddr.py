from __future__ import annotations

import ast
from dataclasses import dataclass, field

from agentic_compiler.errors import Diagnostic
from agentic_compiler.syntax import (
    AssignStmt,
    Binary,
    BreakStmt,
    Call,
    ContinueStmt,
    Expr,
    ExprStmt,
    ForStmt,
    IfStmt,
    IndexAssignStmt,
    LetStmt,
    ListExpr,
    Literal,
    Name,
    PrintStmt,
    Program,
    ReturnStmt,
    Stmt,
    Unary,
    WhileStmt,
)


@dataclass
class IRRunResult:
    status: str
    stdout: str = ""
    diagnostics: list[Diagnostic] = field(default_factory=list)


def emit_ir(program: Program) -> str:
    generator = IRGenerator()
    generator.program(program)
    return "\n".join(generator.lines) + "\n"


class IRGenerator:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.temp_count = 0
        self.label_count = 0
        self.loop_stack: list[tuple[str, str]] = []

    def temp(self) -> str:
        name = f"t{self.temp_count}"
        self.temp_count += 1
        return name

    def label(self) -> str:
        name = f"L{self.label_count}"
        self.label_count += 1
        return name

    def emit(self, text: str) -> None:
        self.lines.append(text)

    def program(self, program: Program) -> None:
        for statement in program.body:
            self.stmt(statement)

    def stmt(self, statement: Stmt) -> None:
        if isinstance(statement, LetStmt):
            self.assign_expr(statement.name, statement.value)
        elif isinstance(statement, AssignStmt):
            self.assign_expr(statement.name, statement.value)
        elif isinstance(statement, IndexAssignStmt):
            self.emit(f"# unsupported-ir-list-write {statement!r}")
        elif isinstance(statement, PrintStmt):
            self.emit(f"print {self.expr(statement.value)}")
        elif isinstance(statement, IfStmt):
            else_label = self.label()
            end_label = self.label()
            condition = self.expr(statement.condition)
            self.emit(f"ifz {condition} goto {else_label}")
            for child in statement.then_body:
                self.stmt(child)
            self.emit(f"goto {end_label}")
            self.emit(f"{else_label}:")
            for child in statement.else_body:
                self.stmt(child)
            self.emit(f"{end_label}:")
        elif isinstance(statement, WhileStmt):
            start_label = self.label()
            end_label = self.label()
            self.loop_stack.append((start_label, end_label))
            self.emit(f"{start_label}:")
            condition = self.expr(statement.condition)
            self.emit(f"ifz {condition} goto {end_label}")
            for child in statement.body:
                self.stmt(child)
            self.emit(f"goto {start_label}")
            self.emit(f"{end_label}:")
            self.loop_stack.pop()
        elif isinstance(statement, ForStmt):
            if isinstance(statement.iterable, ListExpr):
                for item in statement.iterable.items:
                    self.assign_expr(statement.name, item)
                    for child in statement.body:
                        self.stmt(child)
            else:
                self.emit(f"# for {statement.name} in {self.expr(statement.iterable)}")
        elif isinstance(statement, BreakStmt):
            if self.loop_stack:
                self.emit(f"goto {self.loop_stack[-1][1]}")
        elif isinstance(statement, ContinueStmt):
            if self.loop_stack:
                self.emit(f"goto {self.loop_stack[-1][0]}")
        elif isinstance(statement, ExprStmt):
            self.expr(statement.value)
        elif isinstance(statement, ReturnStmt):
            value = "" if statement.value is None else f" {self.expr(statement.value)}"
            self.emit(f"return{value}")
        else:
            self.emit(f"# unsupported-ir {statement!r}")

    def assign_expr(self, target: str, expression: Expr) -> None:
        if isinstance(expression, Binary):
            left = self.expr(expression.left)
            right = self.expr(expression.right)
            self.emit(f"{target} = {left} {expression.op} {right}")
            return
        if isinstance(expression, Unary):
            right = self.expr(expression.right)
            self.emit(f"{target} = {expression.op}{right}")
            return
        self.emit(f"{target} = {self.expr(expression)}")

    def expr(self, expression: Expr) -> str:
        if isinstance(expression, Literal):
            if isinstance(expression.value, bool):
                return "true" if expression.value else "false"
            return repr(expression.value)
        if isinstance(expression, Name):
            return expression.name
        if isinstance(expression, Unary):
            right = self.expr(expression.right)
            out = self.temp()
            self.emit(f"{out} = {expression.op}{right}")
            return out
        if isinstance(expression, Binary):
            left = self.expr(expression.left)
            right = self.expr(expression.right)
            out = self.temp()
            self.emit(f"{out} = {left} {expression.op} {right}")
            return out
        if isinstance(expression, Call):
            args = ", ".join(self.expr(arg) for arg in expression.args)
            out = self.temp()
            self.emit(f"{out} = call {expression.callee}({args})")
            return out
        if isinstance(expression, ListExpr):
            out = self.temp()
            self.emit(f"{out} = list {', '.join(self.expr(item) for item in expression.items)}")
            return out
        out = self.temp()
        self.emit(f"{out} = unsupported")
        return out


def run_ir(ir_source: str) -> IRRunResult:
    lines = [
        line.strip()
        for line in ir_source.splitlines()
        if line.strip() and not line.startswith("#")
    ]
    labels = {line[:-1]: index for index, line in enumerate(lines) if line.endswith(":")}
    env: dict[str, object] = {}
    output: list[str] = []
    pc = 0
    try:
        while pc < len(lines):
            line = lines[pc]
            if line.endswith(":"):
                pc += 1
                continue
            if line.startswith("goto "):
                pc = labels[line[5:]]
                continue
            if line.startswith("ifz "):
                condition, label = line[4:].split(" goto ", 1)
                if not bool(value(condition, env)):
                    pc = labels[label]
                    continue
                pc += 1
                continue
            if line.startswith("print "):
                output.append(str(value(line[6:], env)))
                pc += 1
                continue
            if " = " in line:
                name, rhs = line.split(" = ", 1)
                env[name] = eval_rhs(rhs, env)
                pc += 1
                continue
            if line.startswith("return"):
                break
            pc += 1
    except Exception as exc:  # pragma: no cover - defensive wrapper
        return IRRunResult("failed", "\n".join(output), [Diagnostic("AC310", str(exc))])
    stdout = "\n".join(output)
    if stdout:
        stdout += "\n"
    return IRRunResult("passed", stdout)


def eval_rhs(rhs: str, env: dict[str, object]) -> object:
    if rhs.startswith("call ") or rhs.startswith("list ") or rhs == "unsupported":
        raise ValueError(f"IR runner cannot execute {rhs}")
    for op in ["||", "&&", "==", "!=", "<=", ">=", "<", ">", "+", "-", "*", "/", "%"]:
        needle = f" {op} "
        if needle in rhs:
            left, right = rhs.split(needle, 1)
            return apply_op(op, value(left, env), value(right, env))
    if rhs.startswith("!"):
        return not bool(value(rhs[1:], env))
    if rhs.startswith("-") and not rhs[1:].isdigit():
        raw = value(rhs[1:], env)
        if not isinstance(raw, int):
            raise TypeError("Unary minus expects Int")
        return -raw
    return value(rhs, env)


def value(text: str, env: dict[str, object]) -> object:
    text = text.strip()
    if text == "true":
        return True
    if text == "false":
        return False
    if text in env:
        return env[text]
    return ast.literal_eval(text)


def apply_op(op: str, left: object, right: object) -> object:
    if op == "+":
        return left + right  # type: ignore[operator]
    if op == "-":
        return left - right  # type: ignore[operator]
    if op == "*":
        return left * right  # type: ignore[operator]
    if op == "/":
        return left // right  # type: ignore[operator]
    if op == "%":
        return left % right  # type: ignore[operator]
    if op == "<":
        return left < right  # type: ignore[operator]
    if op == "<=":
        return left <= right  # type: ignore[operator]
    if op == ">":
        return left > right  # type: ignore[operator]
    if op == ">=":
        return left >= right  # type: ignore[operator]
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    if op == "&&":
        return bool(left) and bool(right)
    if op == "||":
        return bool(left) or bool(right)
    raise ValueError(f"Unknown IR operator {op}")
