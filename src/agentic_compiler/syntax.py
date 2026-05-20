from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TypeName:
    name: str
    item: TypeName | None = None


@dataclass(frozen=True)
class Expr:
    pass


@dataclass(frozen=True)
class Stmt:
    pass


@dataclass(frozen=True)
class Program:
    body: list[Stmt]


@dataclass(frozen=True)
class LetStmt(Stmt):
    name: str
    annotation: TypeName | None
    value: Expr
    mutable: bool


@dataclass(frozen=True)
class AssignStmt(Stmt):
    name: str
    value: Expr


@dataclass(frozen=True)
class IndexAssignStmt(Stmt):
    target: Index
    value: Expr


@dataclass(frozen=True)
class PrintStmt(Stmt):
    value: Expr


@dataclass(frozen=True)
class ReturnStmt(Stmt):
    value: Expr | None


@dataclass(frozen=True)
class BreakStmt(Stmt):
    pass


@dataclass(frozen=True)
class ContinueStmt(Stmt):
    pass


@dataclass(frozen=True)
class IfStmt(Stmt):
    condition: Expr
    then_body: list[Stmt]
    else_body: list[Stmt]


@dataclass(frozen=True)
class WhileStmt(Stmt):
    condition: Expr
    body: list[Stmt]


@dataclass(frozen=True)
class ForStmt(Stmt):
    name: str
    iterable: Expr
    body: list[Stmt]


@dataclass(frozen=True)
class FnStmt(Stmt):
    name: str
    params: list[tuple[str, TypeName]]
    return_type: TypeName
    body: list[Stmt]


@dataclass(frozen=True)
class ExprStmt(Stmt):
    value: Expr


@dataclass(frozen=True)
class Literal(Expr):
    value: object


@dataclass(frozen=True)
class Name(Expr):
    name: str


@dataclass(frozen=True)
class ListExpr(Expr):
    items: list[Expr]


@dataclass(frozen=True)
class Unary(Expr):
    op: str
    right: Expr


@dataclass(frozen=True)
class Binary(Expr):
    left: Expr
    op: str
    right: Expr


@dataclass(frozen=True)
class Call(Expr):
    callee: str
    args: list[Expr]


@dataclass(frozen=True)
class Index(Expr):
    value: Expr
    index: Expr
