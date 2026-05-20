from __future__ import annotations

from agentic_compiler.errors import CompileError, Diagnostic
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
from agentic_compiler.tokens import Token, TokenKind


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def cur(self) -> Token:
        return self.tokens[self.pos]

    def prev(self) -> Token:
        return self.tokens[self.pos - 1]

    def check(self, kind: TokenKind) -> bool:
        return self.cur().kind == kind

    def at_end(self) -> bool:
        return self.check(TokenKind.EOF)

    def adv(self) -> Token:
        if not self.at_end():
            self.pos += 1
        return self.prev()

    def match(self, *kinds: TokenKind) -> bool:
        if self.cur().kind in kinds:
            self.adv()
            return True
        return False

    def expect(self, kind: TokenKind, message: str) -> Token:
        if self.check(kind):
            return self.adv()
        token = self.cur()
        raise CompileError([Diagnostic("AC110", message, token.line, token.column)])

    def parse(self) -> Program:
        body: list[Stmt] = []
        while not self.at_end():
            if self.match(TokenKind.SEMICOLON):
                continue
            body.append(self.stmt())
        return Program(body)

    def stmt(self) -> Stmt:
        if self.match(TokenKind.LET):
            return self.declaration(mutable=False)
        if self.match(TokenKind.VAR):
            return self.declaration(mutable=True)
        if self.match(TokenKind.FN):
            return self.fn()
        if self.match(TokenKind.RETURN):
            if self.check(TokenKind.RBRACE) or self.check(TokenKind.EOF):
                return ReturnStmt(None)
            return ReturnStmt(self.expr())
        if self.match(TokenKind.BREAK):
            return BreakStmt()
        if self.match(TokenKind.CONTINUE):
            return ContinueStmt()
        if self.match(TokenKind.IF):
            return self.if_stmt()
        if self.match(TokenKind.WHILE):
            return WhileStmt(self.expr(), self.block())
        if self.match(TokenKind.FOR):
            name = self.expect(TokenKind.IDENT, "Expected loop variable.").lexeme
            self.expect(TokenKind.IN, "Expected 'in' in for loop.")
            return ForStmt(name, self.expr(), self.block())
        if self.match(TokenKind.PRINT):
            self.expect(TokenKind.LPAREN, "Expected '(' after print.")
            value = self.expr()
            self.expect(TokenKind.RPAREN, "Expected ')' after print value.")
            return PrintStmt(value)
        expression = self.expr()
        if self.match(TokenKind.EQUAL):
            value = self.expr()
            if isinstance(expression, Name):
                return AssignStmt(expression.name, value)
            if isinstance(expression, Index):
                return IndexAssignStmt(expression, value)
            token = self.prev()
            raise CompileError(
                [Diagnostic("AC113", "Invalid assignment target.", token.line, token.column)]
            )
        return ExprStmt(expression)

    def declaration(self, *, mutable: bool) -> LetStmt:
        name = self.expect(TokenKind.IDENT, "Expected variable name.").lexeme
        annotation = None
        if self.match(TokenKind.COLON):
            annotation = self.type_name()
        self.expect(TokenKind.EQUAL, "Expected '=' in declaration.")
        return LetStmt(name, annotation, self.expr(), mutable)

    def fn(self) -> FnStmt:
        name = self.expect(TokenKind.IDENT, "Expected function name.").lexeme
        self.expect(TokenKind.LPAREN, "Expected '(' after function name.")
        params: list[tuple[str, TypeName]] = []
        if not self.check(TokenKind.RPAREN):
            while True:
                param_name = self.expect(TokenKind.IDENT, "Expected parameter name.").lexeme
                self.expect(TokenKind.COLON, "Expected parameter type.")
                params.append((param_name, self.type_name()))
                if not self.match(TokenKind.COMMA):
                    break
        self.expect(TokenKind.RPAREN, "Expected ')' after parameters.")
        self.expect(TokenKind.ARROW, "Expected '->' before return type.")
        return_type = self.type_name()
        return FnStmt(name, params, return_type, self.block())

    def type_name(self) -> TypeName:
        name = self.expect(TokenKind.IDENT, "Expected type name.").lexeme
        if name == "List" and self.match(TokenKind.LBRACKET):
            item = self.type_name()
            self.expect(TokenKind.RBRACKET, "Expected ']' after list type.")
            return TypeName(name, item)
        return TypeName(name)

    def block(self) -> list[Stmt]:
        self.expect(TokenKind.LBRACE, "Expected block.")
        body: list[Stmt] = []
        while not self.check(TokenKind.RBRACE) and not self.at_end():
            body.append(self.stmt())
        self.expect(TokenKind.RBRACE, "Expected '}' after block.")
        return body

    def if_stmt(self) -> IfStmt:
        condition = self.expr()
        then_body = self.block()
        else_body: list[Stmt] = []
        if self.match(TokenKind.ELSE):
            if self.match(TokenKind.IF):
                else_body = [self.if_stmt()]
            else:
                else_body = self.block()
        return IfStmt(condition, then_body, else_body)

    def expr(self) -> Expr:
        return self.or_()

    def or_(self) -> Expr:
        expression = self.and_()
        while self.match(TokenKind.OR):
            expression = Binary(expression, "||", self.and_())
        return expression

    def and_(self) -> Expr:
        expression = self.equality()
        while self.match(TokenKind.AND):
            expression = Binary(expression, "&&", self.equality())
        return expression

    def equality(self) -> Expr:
        expression = self.comparison()
        while self.match(TokenKind.EQEQ, TokenKind.NEQ):
            expression = Binary(expression, self.prev().lexeme, self.comparison())
        return expression

    def comparison(self) -> Expr:
        expression = self.term()
        while self.match(TokenKind.LT, TokenKind.LTE, TokenKind.GT, TokenKind.GTE):
            expression = Binary(expression, self.prev().lexeme, self.term())
        return expression

    def term(self) -> Expr:
        expression = self.factor()
        while self.match(TokenKind.PLUS, TokenKind.MINUS):
            expression = Binary(expression, self.prev().lexeme, self.factor())
        return expression

    def factor(self) -> Expr:
        expression = self.unary()
        while self.match(TokenKind.STAR, TokenKind.SLASH, TokenKind.PERCENT):
            expression = Binary(expression, self.prev().lexeme, self.unary())
        return expression

    def unary(self) -> Expr:
        if self.match(TokenKind.BANG, TokenKind.MINUS):
            return Unary(self.prev().lexeme, self.unary())
        return self.postfix()

    def postfix(self) -> Expr:
        expression = self.primary()
        while True:
            if self.match(TokenKind.LPAREN):
                if not isinstance(expression, Name):
                    token = self.prev()
                    raise CompileError(
                        [
                            Diagnostic(
                                "AC111",
                                "Can only call named functions.",
                                token.line,
                                token.column,
                            )
                        ]
                    )
                args: list[Expr] = []
                if not self.check(TokenKind.RPAREN):
                    while True:
                        args.append(self.expr())
                        if not self.match(TokenKind.COMMA):
                            break
                self.expect(TokenKind.RPAREN, "Expected ')' after arguments.")
                expression = Call(expression.name, args)
            elif self.match(TokenKind.LBRACKET):
                index = self.expr()
                self.expect(TokenKind.RBRACKET, "Expected ']' after index.")
                expression = Index(expression, index)
            else:
                break
        return expression

    def primary(self) -> Expr:
        if self.match(TokenKind.INT, TokenKind.STRING, TokenKind.TRUE, TokenKind.FALSE):
            return Literal(self.prev().literal)
        if self.match(TokenKind.IDENT):
            return Name(self.prev().lexeme)
        if self.match(TokenKind.LPAREN):
            expression = self.expr()
            self.expect(TokenKind.RPAREN, "Expected ')' after expression.")
            return expression
        if self.match(TokenKind.LBRACKET):
            items: list[Expr] = []
            if not self.check(TokenKind.RBRACKET):
                while True:
                    items.append(self.expr())
                    if not self.match(TokenKind.COMMA):
                        break
            self.expect(TokenKind.RBRACKET, "Expected ']' after list.")
            return ListExpr(items)
        token = self.cur()
        raise CompileError([Diagnostic("AC112", "Expected expression.", token.line, token.column)])


def parse_tokens(tokens: list[Token]) -> Program:
    return Parser(tokens).parse()
