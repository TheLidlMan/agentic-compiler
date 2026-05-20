from typer.testing import CliRunner

from agentic_compiler.cli import app


def test_cli_check_compile_and_run(tmp_path):
    source = tmp_path / 'main.ag'
    output = tmp_path / 'main.py'
    source.write_text('fn add(a: Int, b: Int) -> Int { return a + b } print(add(20, 22))')
    runner = CliRunner()

    check = runner.invoke(app, ['check', str(source)])
    assert check.exit_code == 0
    assert 'OK' in check.output

    compiled = runner.invoke(app, ['compile', str(source), '--out', str(output)])
    assert compiled.exit_code == 0
    assert output.exists()
    assert 'def add' in output.read_text()

    run = runner.invoke(app, ['run', str(source)])
    assert run.exit_code == 0
    assert '42' in run.output


def test_cli_tokens_and_ast(tmp_path):
    source = tmp_path / 'main.ag'
    source.write_text('let x: Int = 1 + 2 print(x)')
    runner = CliRunner()

    tokens = runner.invoke(app, ['tokens', str(source)])
    assert tokens.exit_code == 0
    assert 'LET' in tokens.output
    assert 'PRINT' in tokens.output

    tree = runner.invoke(app, ['ast', str(source)])
    assert tree.exit_code == 0
    assert 'LetStmt' in tree.output
