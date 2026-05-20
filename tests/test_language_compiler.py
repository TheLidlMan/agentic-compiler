import ast

import pytest

from agentic_compiler import check_source, compile_source, run_source, tokenize
from agentic_compiler.errors import CompileError
from agentic_compiler.tokens import TokenKind


def test_lexer_tokenizes_language_constructs():
    tokens = tokenize('fn add(a: Int, b: Int) -> Int { return a + b } // ok')
    kinds = [token.kind for token in tokens]
    assert kinds == [
        TokenKind.FN,
        TokenKind.IDENT,
        TokenKind.LPAREN,
        TokenKind.IDENT,
        TokenKind.COLON,
        TokenKind.IDENT,
        TokenKind.COMMA,
        TokenKind.IDENT,
        TokenKind.COLON,
        TokenKind.IDENT,
        TokenKind.RPAREN,
        TokenKind.ARROW,
        TokenKind.IDENT,
        TokenKind.LBRACE,
        TokenKind.RETURN,
        TokenKind.IDENT,
        TokenKind.PLUS,
        TokenKind.IDENT,
        TokenKind.RBRACE,
        TokenKind.EOF,
    ]


def test_compile_generates_readable_python_for_function():
    result = compile_source('fn add(a: Int, b: Int) -> Int { return a + b } print(add(2, 5))')
    assert result.status == 'passed'
    assert result.python_source is not None
    ast.parse(result.python_source)
    assert 'def add(a: int, b: int) -> int:' in result.python_source
    assert 'print(add(2, 5))' in result.python_source


def test_run_executes_arithmetic_and_prints(capsys):
    result = run_source('let x: Int = 1 + 2 * 3 print(x)')
    assert result.status == 'passed'
    assert result.stdout.strip() == '7'
    captured = capsys.readouterr()
    assert captured.out == ''


def test_run_executes_recursion():
    source = """
    fn fact(n: Int) -> Int {
      if n <= 1 { return 1 } else { return n * fact(n - 1) }
    }
    print(fact(5))
    """
    assert run_source(source).stdout.strip() == '120'


def test_run_executes_while_and_for_loops():
    source = """
    var total: Int = 0
    var i: Int = 0
    while i < 3 {
      total = total + i
      i = i + 1
    }
    for item in [1, 2, 3] {
      total = total + item
    }
    print(total)
    """
    assert run_source(source).stdout.strip() == '9'


def test_typechecker_rejects_assignment_to_let():
    result = check_source('let x: Int = 1 x = 2')
    assert result.status == 'failed'
    assert 'immutable' in result.diagnostics[0].message.lower()


def test_typechecker_rejects_wrong_argument_type():
    result = check_source('fn inc(n: Int) -> Int { return n + 1 } print(inc("no"))')
    assert result.status == 'failed'
    assert 'argument 1' in result.diagnostics[0].message.lower()


def test_empty_list_requires_annotation():
    assert check_source('let xs = []').status == 'failed'
    assert check_source('let xs: List[Int] = [] print(len(xs))').status == 'passed'


def test_sandbox_blocks_import_escape():
    result = run_source('print(__import__("os"))')
    assert result.status == 'failed'
    assert 'undefined' in result.diagnostics[0].message.lower()


def test_syntax_errors_have_location():
    with pytest.raises(CompileError) as exc:
        compile_source('let x: Int = ')
    assert exc.value.diagnostics
    assert exc.value.diagnostics[0].line >= 1
