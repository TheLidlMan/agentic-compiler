from __future__ import annotations

from agentic_compiler.syntax import (
    AssignStmt,
    Binary,
    BreakStmt,
    Call,
    ContinueStmt,
    Expr,
    ExprStmt,
    FnStmt,
    ForStmt,
    IfStmt,
    Index,
    IndexAssignStmt,
    LetStmt,
    ListExpr,
    Literal,
    Name,
    PrintStmt,
    Program,
    ReturnStmt,
    Stmt,
    TypeName,
    Unary,
    WhileStmt,
)


def py_type(type_name: TypeName) -> str:
    if type_name.name == "Int":
        return "int"
    if type_name.name == "Bool":
        return "bool"
    if type_name.name == "String":
        return "str"
    if type_name.name == "Void":
        return "None"
    if type_name.name == "List" and type_name.item is not None:
        return f"list[{py_type(type_name.item)}]"
    return "object"


def emit(program: Program) -> str:
    generator = Generator()
    functions = [statement for statement in program.body if isinstance(statement, FnStmt)]
    top_level = [statement for statement in program.body if not isinstance(statement, FnStmt)]
    for statement in functions + top_level:
        generator.stmt(statement)
    return "\n".join(generator.lines) + "\n"


class Generator:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.indent = 0

    def line(self, text: str) -> None:
        self.lines.append("    " * self.indent + text)

    def block(self, body: list[Stmt]) -> None:
        self.indent += 1
        if not body:
            self.line("pass")
        for statement in body:
            self.stmt(statement)
        self.indent -= 1

    def stmt(self, statement: Stmt) -> None:
        if isinstance(statement, LetStmt):
            self.line(f"{statement.name} = {self.expr(statement.value)}")
        elif isinstance(statement, AssignStmt):
            self.line(f"{statement.name} = {self.expr(statement.value)}")
        elif isinstance(statement, IndexAssignStmt):
            self.line(f"{self.expr(statement.target)} = {self.expr(statement.value)}")
        elif isinstance(statement, PrintStmt):
            self.line(f"print({self.expr(statement.value)})")
        elif isinstance(statement, ReturnStmt):
            if statement.value is None:
                self.line("return")
            else:
                self.line(f"return {self.expr(statement.value)}")
        elif isinstance(statement, BreakStmt):
            self.line("break")
        elif isinstance(statement, ContinueStmt):
            self.line("continue")
        elif isinstance(statement, IfStmt):
            self.line(f"if {self.expr(statement.condition)}:")
            self.block(statement.then_body)
            if statement.else_body:
                self.line("else:")
                self.block(statement.else_body)
        elif isinstance(statement, WhileStmt):
            self.line(f"while {self.expr(statement.condition)}:")
            self.block(statement.body)
        elif isinstance(statement, ForStmt):
            self.line(f"for {statement.name} in {self.expr(statement.iterable)}:")
            self.block(statement.body)
        elif isinstance(statement, FnStmt):
            params = ", ".join(
                f"{name}: {py_type(param_type)}" for name, param_type in statement.params
            )
            return_type = py_type(statement.return_type)
            self.line(f"def {statement.name}({params}) -> {return_type}:")
            self.block(statement.body)
            self.line("")
        elif isinstance(statement, ExprStmt):
            self.line(self.expr(statement.value))

    def expr(self, expression: Expr) -> str:
        if isinstance(expression, Literal):
            if isinstance(expression.value, bool):
                return "True" if expression.value else "False"
            return repr(expression.value)
        if isinstance(expression, Name):
            return expression.name
        if isinstance(expression, ListExpr):
            return "[" + ", ".join(self.expr(item) for item in expression.items) + "]"
        if isinstance(expression, Unary):
            prefix = "not " if expression.op == "!" else "-"
            return f"({prefix}{self.expr(expression.right)})"
        if isinstance(expression, Binary):
            left = self.expr(expression.left)
            operator = self.op(expression.op)
            right = self.expr(expression.right)
            return f"({left} {operator} {right})"
        if isinstance(expression, Call):
            args = ", ".join(self.expr(arg) for arg in expression.args)
            if expression.callee == "range":
                return f"list(range({args}))"
            return f"{expression.callee}({args})"
        if isinstance(expression, Index):
            return f"{self.expr(expression.value)}[{self.expr(expression.index)}]"
        raise TypeError(expression)

    @staticmethod
    def op(operator: str) -> str:
        return {"&&": "and", "||": "or", "/": "//"}.get(operator, operator)
