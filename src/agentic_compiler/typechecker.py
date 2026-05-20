from __future__ import annotations

from dataclasses import dataclass

from agentic_compiler.errors import Diagnostic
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

VALID_PRIMITIVES = {"Int", "Bool", "String", "Void"}


@dataclass(frozen=True)
class Binding:
    typ: str
    mutable: bool


def type_name_to_string(type_name: TypeName) -> str:
    if type_name.item is not None:
        return f"List[{type_name_to_string(type_name.item)}]"
    return type_name.name


def list_item_type(type_name: str) -> str | None:
    if type_name.startswith("List[") and type_name.endswith("]"):
        return type_name[5:-1]
    return None


def type_is_valid(type_name: TypeName, *, allow_void: bool) -> bool:
    if type_name.name == "List":
        return type_name.item is not None and type_is_valid(type_name.item, allow_void=False)
    if type_name.name == "Void":
        return allow_void
    return type_name.name in VALID_PRIMITIVES


class TypeChecker:
    def __init__(self) -> None:
        self.scopes: list[dict[str, Binding]] = [{}]
        self.funcs: dict[str, tuple[list[str], str]] = {}
        self.diagnostics: list[Diagnostic] = []
        self.current_return: str | None = None
        self.loop_depth = 0

    def err(self, message: str) -> None:
        self.diagnostics.append(Diagnostic("AC200", message))

    def lookup(self, name: str) -> Binding | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def define(self, name: str, typ: str, *, mutable: bool) -> None:
        if name in self.scopes[-1]:
            self.err(f"Binding {name} already defined in this scope.")
            return
        self.scopes[-1][name] = Binding(typ, mutable)

    def check(self, program: Program) -> list[Diagnostic]:
        for statement in program.body:
            if isinstance(statement, FnStmt):
                if statement.name in self.funcs:
                    self.err(f"Function {statement.name} already defined.")
                    continue
                if not self.validate_type(statement.return_type, allow_void=True):
                    continue
                params: list[str] = []
                seen_params: set[str] = set()
                for param_name, param_type in statement.params:
                    if param_name in seen_params:
                        self.err(f"Parameter {param_name} already defined.")
                    seen_params.add(param_name)
                    if self.validate_type(param_type, allow_void=False):
                        params.append(type_name_to_string(param_type))
                self.funcs[statement.name] = (params, type_name_to_string(statement.return_type))
        for statement in program.body:
            self.stmt(statement)
        return self.diagnostics

    def validate_type(self, type_name: TypeName, *, allow_void: bool) -> bool:
        if type_is_valid(type_name, allow_void=allow_void):
            return True
        self.err(f"Unknown type {type_name_to_string(type_name)}.")
        return False

    def stmt(self, statement: Stmt) -> None:
        if isinstance(statement, LetStmt):
            expected = None
            if statement.annotation is not None:
                if not self.validate_type(statement.annotation, allow_void=False):
                    expected = "Error"
                else:
                    expected = type_name_to_string(statement.annotation)
            expr_expected = expected if expected != "Error" else None
            value_type = self.expr(statement.value, expected=expr_expected)
            declared_type = expected or value_type
            if value_type != "Error" and declared_type != value_type:
                self.err(
                    f"Cannot initialize {statement.name} of type {declared_type} with {value_type}."
                )
            self.define(statement.name, declared_type, mutable=statement.mutable)
        elif isinstance(statement, AssignStmt):
            binding = self.lookup(statement.name)
            if binding is None:
                self.err(f"Undefined variable {statement.name}.")
                return
            if not binding.mutable:
                self.err(f"Cannot assign to immutable binding {statement.name}.")
            value_type = self.expr(statement.value)
            if value_type != "Error" and value_type != binding.typ:
                self.err(f"Cannot assign {value_type} to {binding.typ}.")
        elif isinstance(statement, IndexAssignStmt):
            self.index_assign(statement)
        elif isinstance(statement, PrintStmt):
            self.expr(statement.value)
        elif isinstance(statement, ReturnStmt):
            if self.current_return is None:
                self.err("Return outside function.")
                return
            return_type = "Void" if statement.value is None else self.expr(statement.value)
            if self.current_return != return_type and return_type != "Error":
                self.err(f"Return type {return_type} does not match {self.current_return}.")
        elif isinstance(statement, BreakStmt):
            if self.loop_depth == 0:
                self.err("break outside loop.")
        elif isinstance(statement, ContinueStmt):
            if self.loop_depth == 0:
                self.err("continue outside loop.")
        elif isinstance(statement, IfStmt):
            if self.expr(statement.condition) != "Bool":
                self.err("If condition must be Bool.")
            self.block(statement.then_body)
            self.block(statement.else_body)
        elif isinstance(statement, WhileStmt):
            if self.expr(statement.condition) != "Bool":
                self.err("While condition must be Bool.")
            self.loop_depth += 1
            self.block(statement.body)
            self.loop_depth -= 1
        elif isinstance(statement, ForStmt):
            iterable_type = self.expr(statement.iterable)
            item_type = list_item_type(iterable_type)
            if item_type is None:
                self.err("For loop iterable must be a List.")
                item_type = "Error"
            self.loop_depth += 1
            self.scopes.append({})
            self.define(statement.name, item_type, mutable=False)
            for child in statement.body:
                self.stmt(child)
            self.scopes.pop()
            self.loop_depth -= 1
        elif isinstance(statement, FnStmt):
            previous_return = self.current_return
            self.current_return = type_name_to_string(statement.return_type)
            self.scopes.append({})
            for name, param_type in statement.params:
                self.define(name, type_name_to_string(param_type), mutable=False)
            for child in statement.body:
                self.stmt(child)
            if self.current_return != "Void" and not self.block_always_returns(statement.body):
                self.err(f"Missing return in function {statement.name}.")
            self.scopes.pop()
            self.current_return = previous_return
        elif isinstance(statement, ExprStmt):
            self.expr(statement.value)

    def index_assign(self, statement: IndexAssignStmt) -> None:
        target_type = self.expr(statement.target.value)
        item_type = list_item_type(target_type)
        if item_type is None:
            self.err("Can only index lists.")
            item_type = "Error"
        if isinstance(statement.target.value, Name):
            binding = self.lookup(statement.target.value.name)
            if binding is not None and not binding.mutable:
                self.err(f"Cannot mutate immutable binding {statement.target.value.name}.")
        if self.expr(statement.target.index) != "Int":
            self.err("List index must be Int.")
        value_type = self.expr(statement.value)
        if item_type != "Error" and value_type != "Error" and value_type != item_type:
            self.err(f"List assignment expected {item_type}, got {value_type}.")

    def block(self, body: list[Stmt]) -> None:
        self.scopes.append({})
        for statement in body:
            self.stmt(statement)
        self.scopes.pop()

    def block_always_returns(self, body: list[Stmt]) -> bool:
        return any(self.stmt_always_returns(statement) for statement in body)

    def stmt_always_returns(self, statement: Stmt) -> bool:
        if isinstance(statement, ReturnStmt):
            return True
        if isinstance(statement, IfStmt):
            return bool(statement.else_body) and self.block_always_returns(
                statement.then_body
            ) and self.block_always_returns(statement.else_body)
        return False

    def expr(self, expression: Expr, *, expected: str | None = None) -> str:
        if isinstance(expression, Literal):
            if isinstance(expression.value, bool):
                return "Bool"
            if isinstance(expression.value, int):
                return "Int"
            return "String"
        if isinstance(expression, Name):
            binding = self.lookup(expression.name)
            if binding is not None:
                return binding.typ
            self.err(f"Undefined name {expression.name}.")
            return "Error"
        if isinstance(expression, ListExpr):
            return self.list_expr(expression, expected=expected)
        if isinstance(expression, Unary):
            return self.unary_expr(expression)
        if isinstance(expression, Binary):
            return self.binary_expr(expression)
        if isinstance(expression, Call):
            return self.call_expr(expression)
        if isinstance(expression, Index):
            value_type = self.expr(expression.value)
            item_type = list_item_type(value_type)
            if item_type is None:
                self.err("Can only index lists.")
                return "Error"
            if self.expr(expression.index) != "Int":
                self.err("List index must be Int.")
            return item_type
        return "Error"

    def list_expr(self, expression: ListExpr, *, expected: str | None = None) -> str:
        if not expression.items:
            if expected is not None and list_item_type(expected) is not None:
                return expected
            self.err("Cannot infer element type for empty list.")
            return "Error"
        item_types = [self.expr(item) for item in expression.items]
        first = item_types[0]
        if any(item_type != first for item_type in item_types):
            self.err("List elements must have the same type.")
            return "Error"
        return f"List[{first}]"

    def unary_expr(self, expression: Unary) -> str:
        right_type = self.expr(expression.right)
        if expression.op == "!" and right_type == "Bool":
            return "Bool"
        if expression.op == "-" and right_type == "Int":
            return "Int"
        self.err(f"Invalid unary operand {right_type}.")
        return "Error"

    def binary_expr(self, expression: Binary) -> str:
        left_type = self.expr(expression.left)
        right_type = self.expr(expression.right)
        if expression.op in {"+", "-", "*", "/", "%"}:
            if expression.op == "+" and left_type == right_type == "String":
                return "String"
            if left_type == right_type == "Int":
                return "Int"
        if expression.op in {"<", "<=", ">", ">="} and left_type == right_type == "Int":
            return "Bool"
        if expression.op in {"==", "!="} and left_type == right_type:
            return "Bool"
        if expression.op in {"&&", "||"} and left_type == right_type == "Bool":
            return "Bool"
        self.err(f"Operator {expression.op} cannot be applied to {left_type} and {right_type}.")
        return "Error"

    def call_expr(self, expression: Call) -> str:
        if expression.callee == "len":
            return self.len_call(expression)
        if expression.callee == "str":
            return self.str_call(expression)
        if expression.callee == "range":
            return self.range_call(expression)
        signature = self.funcs.get(expression.callee)
        if signature is None:
            self.err(f"Undefined function {expression.callee}.")
            return "Error"
        params, return_type = signature
        if len(params) != len(expression.args):
            self.err(f"Function {expression.callee} expects {len(params)} arguments.")
            return "Error"
        for index, (arg, param_type) in enumerate(zip(expression.args, params, strict=True), 1):
            arg_type = self.expr(arg)
            if arg_type != param_type:
                self.err(
                    f"Argument {index} to {expression.callee} has type {arg_type}, "
                    f"expected {param_type}."
                )
        return return_type

    def len_call(self, expression: Call) -> str:
        if len(expression.args) != 1:
            self.err("len expects 1 argument.")
            return "Error"
        if list_item_type(self.expr(expression.args[0])) is None:
            self.err("len expects a list.")
            return "Error"
        return "Int"

    def str_call(self, expression: Call) -> str:
        if len(expression.args) != 1:
            self.err("str expects 1 argument.")
            return "Error"
        self.expr(expression.args[0])
        return "String"

    def range_call(self, expression: Call) -> str:
        if len(expression.args) not in {1, 2, 3}:
            self.err("range expects 1 to 3 Int arguments.")
            return "Error"
        for arg in expression.args:
            if self.expr(arg) != "Int":
                self.err("range expects Int arguments.")
                return "Error"
        return "List[Int]"


def check_program(program: Program) -> list[Diagnostic]:
    return TypeChecker().check(program)
