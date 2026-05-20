from __future__ import annotations

from agentic_compiler.errors import CompileError, Diagnostic
from agentic_compiler.tokens import Token, TokenKind

KEYWORDS = {
    "let": TokenKind.LET,
    "var": TokenKind.VAR,
    "fn": TokenKind.FN,
    "return": TokenKind.RETURN,
    "break": TokenKind.BREAK,
    "continue": TokenKind.CONTINUE,
    "if": TokenKind.IF,
    "else": TokenKind.ELSE,
    "while": TokenKind.WHILE,
    "for": TokenKind.FOR,
    "in": TokenKind.IN,
    "print": TokenKind.PRINT,
    "true": TokenKind.TRUE,
    "false": TokenKind.FALSE,
}

TWO_CHAR_TOKENS = {
    "->": TokenKind.ARROW,
    "==": TokenKind.EQEQ,
    "!=": TokenKind.NEQ,
    "<=": TokenKind.LTE,
    ">=": TokenKind.GTE,
    "&&": TokenKind.AND,
    "||": TokenKind.OR,
}

ONE_CHAR_TOKENS = {
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    "[": TokenKind.LBRACKET,
    "]": TokenKind.RBRACKET,
    ",": TokenKind.COMMA,
    ":": TokenKind.COLON,
    ";": TokenKind.SEMICOLON,
    "=": TokenKind.EQUAL,
    "!": TokenKind.BANG,
    "<": TokenKind.LT,
    ">": TokenKind.GT,
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "/": TokenKind.SLASH,
    "%": TokenKind.PERCENT,
}


def tokenize(source: str) -> list[Token]:
    lexer = Lexer(source)
    return lexer.tokenize()


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: list[Token] = []
        self.index = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> list[Token]:
        while self.index < len(self.source):
            self.scan_token()
        self.tokens.append(Token(TokenKind.EOF, "", None, self.line, self.column))
        return self.tokens

    def add(
        self,
        kind: TokenKind,
        lexeme: str,
        literal: object | None = None,
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        self.tokens.append(
            Token(kind, lexeme, literal, line or self.line, column or self.column)
        )

    def advance(self) -> str:
        char = self.source[self.index]
        self.index += 1
        self.column += 1
        return char

    def scan_token(self) -> None:
        char = self.source[self.index]
        start_line = self.line
        start_column = self.column
        if char in {" ", "\t", "\r"}:
            self.advance()
            return
        if char == "\n":
            self.index += 1
            self.line += 1
            self.column = 1
            return
        if char == "/" and self.peek_next() == "/":
            self.skip_comment()
            return
        if char.isalpha() or char == "_":
            self.identifier(start_line, start_column)
            return
        if char.isdigit():
            self.integer(start_line, start_column)
            return
        if char == '"':
            self.string(start_line, start_column)
            return
        two = self.source[self.index : self.index + 2]
        if two in TWO_CHAR_TOKENS:
            self.add(TWO_CHAR_TOKENS[two], two, line=start_line, column=start_column)
            self.index += 2
            self.column += 2
            return
        if char in ONE_CHAR_TOKENS:
            self.add(ONE_CHAR_TOKENS[char], char, line=start_line, column=start_column)
            self.advance()
            return
        raise CompileError(
            [Diagnostic("AC102", f"Unexpected character {char!r}.", start_line, start_column)]
        )

    def peek_next(self) -> str:
        if self.index + 1 >= len(self.source):
            return ""
        return self.source[self.index + 1]

    def skip_comment(self) -> None:
        while self.index < len(self.source) and self.source[self.index] != "\n":
            self.advance()

    def identifier(self, start_line: int, start_column: int) -> None:
        start = self.index
        while self.index < len(self.source) and (
            self.source[self.index].isalnum() or self.source[self.index] == "_"
        ):
            self.advance()
        text = self.source[start : self.index]
        kind = KEYWORDS.get(text, TokenKind.IDENT)
        literal: object | None = None
        if kind == TokenKind.TRUE:
            literal = True
        elif kind == TokenKind.FALSE:
            literal = False
        self.add(kind, text, literal, start_line, start_column)

    def integer(self, start_line: int, start_column: int) -> None:
        start = self.index
        while self.index < len(self.source) and self.source[self.index].isdigit():
            self.advance()
        text = self.source[start : self.index]
        self.add(TokenKind.INT, text, int(text), start_line, start_column)

    def string(self, start_line: int, start_column: int) -> None:
        start_index = self.index
        self.advance()
        value = ""
        while self.index < len(self.source) and self.source[self.index] != '"':
            char = self.source[self.index]
            if char == "\n":
                raise CompileError(
                    [Diagnostic("AC100", "Unterminated string.", start_line, start_column)]
                )
            if char == "\\":
                value += self.escape(start_line, start_column)
            else:
                value += self.advance()
        if self.index >= len(self.source):
            raise CompileError(
                [Diagnostic("AC100", "Unterminated string.", start_line, start_column)]
            )
        self.advance()
        lexeme = self.source[start_index : self.index]
        self.add(TokenKind.STRING, lexeme, value, start_line, start_column)

    def escape(self, start_line: int, start_column: int) -> str:
        self.advance()
        if self.index >= len(self.source):
            raise CompileError(
                [Diagnostic("AC101", "Invalid string escape.", start_line, start_column)]
            )
        char = self.advance()
        escapes = {
            "n": "\n",
            "t": "\t",
            "r": "\r",
            '"': '"',
            "\\": "\\",
        }
        return escapes.get(char, char)
