import subprocess
import sys

from typer.testing import CliRunner

from agentic_compiler import check_source, emit_ir_source, run_ir_source, run_source
from agentic_compiler.cli import app


def test_ir_lowers_nested_arithmetic_to_three_address_temporaries():
    ir = emit_ir_source('let x: Int = (1 + 2) * 3 print(x)')
    assert 't0 = 1 + 2' in ir
    assert 'x = t0 * 3' in ir
    assert 'print x' in ir


def test_ir_lowers_while_to_labels_conditional_jump_and_goto():
    source = '''
    var total: Int = 0
    var i: Int = 0
    while i < 3 {
      total = total + i
      i = i + 1
    }
    print(total)
    '''
    ir = emit_ir_source(source)
    assert 'L0:' in ir
    assert 'ifz' in ir
    assert 'goto L0' in ir
    assert 'print total' in ir


def test_ir_runner_executes_loop_program():
    source = '''
    var total: Int = 0
    var i: Int = 0
    while i < 4 {
      total = total + i
      i = i + 1
    }
    print(total)
    '''
    result = run_ir_source(source)
    assert result.status == 'passed'
    assert result.stdout.strip() == '6'


def test_codegen_preserves_grouped_precedence():
    assert run_source('print((1 + 2) * 3)').stdout.strip() == '9'
    assert run_source('print((true || false) && false)').stdout.strip() == 'False'


def test_int_division_is_integer_division():
    assert run_source('print(7 / 2)').stdout.strip() == '3'


def test_forward_function_references_work():
    source = '''
    print(double(21))
    fn double(x: Int) -> Int { return x * 2 }
    '''
    assert run_source(source).stdout.strip() == '42'


def test_typechecker_rejects_unknown_types_and_duplicates():
    result = check_source('let x: Number = 1')
    assert result.status == 'failed'
    assert 'unknown type' in result.diagnostics[0].message.lower()

    result = check_source('let x: Int = 1 let x: Int = 2')
    assert result.status == 'failed'
    assert 'already defined' in result.diagnostics[0].message.lower()

    result = check_source('fn f(x: Int, x: Int) -> Int { return x }')
    assert result.status == 'failed'
    assert 'parameter x already defined' in result.diagnostics[0].message.lower()


def test_non_void_functions_must_definitely_return():
    result = check_source('fn bad(x: Int) -> Int { if x > 0 { return x } }')
    assert result.status == 'failed'
    assert 'missing return' in result.diagnostics[0].message.lower()

    result = check_source('fn ok(x: Int) -> Int { if x > 0 { return x } else { return 0 } }')
    assert result.status == 'passed'


def test_list_index_assignment_is_checked_and_runs():
    source = '''
    var xs: List[Int] = [1, 2, 3]
    xs[1] = 20
    print(xs[1])
    '''
    assert run_source(source).stdout.strip() == '20'

    result = check_source('let xs: List[Int] = [1] xs[0] = 2')
    assert result.status == 'failed'
    assert 'immutable' in result.diagnostics[0].message.lower()

    result = check_source('var xs: List[Int] = [1] xs[0] = "bad"')
    assert result.status == 'failed'
    assert 'expected Int' in result.diagnostics[0].message


def test_else_if_break_continue_and_range_run():
    source = '''
    var total: Int = 0
    for i in range(0, 6) {
      if i == 4 { break }
      if i % 2 == 0 { continue }
      total = total + i
    }
    if total == 99 {
      print("bad")
    } else if total == 4 {
      print("one")
    } else {
      print("other")
    }
    print(total)
    '''
    result = run_source(source)
    assert result.status == 'passed'
    assert result.stdout.strip().splitlines() == ['one', '4']


def test_break_and_continue_outside_loop_are_rejected():
    result = check_source('break')
    assert result.status == 'failed'
    assert 'outside loop' in result.diagnostics[0].message.lower()

    result = check_source('continue')
    assert result.status == 'failed'
    assert 'outside loop' in result.diagnostics[0].message.lower()


def test_cli_ir_command_outputs_three_address_code(tmp_path):
    program = tmp_path / 'main.ag'
    program.write_text('let x: Int = (1 + 2) * 3 print(x)', encoding='utf-8')
    result = CliRunner().invoke(app, ['ir', str(program)])
    assert result.exit_code == 0
    assert 't0 = 1 + 2' in result.stdout
    assert 'print x' in result.stdout


def test_compiled_python_file_runs_forward_references(tmp_path):
    program = tmp_path / 'main.ag'
    output = tmp_path / 'main.py'
    program.write_text(
        'print(double(21)) fn double(x: Int) -> Int { return x * 2 }',
        encoding='utf-8',
    )
    compile_result = CliRunner().invoke(app, ['compile', str(program), '--out', str(output)])
    assert compile_result.exit_code == 0
    completed = subprocess.run(
        [sys.executable, str(output)],
        check=True,
        text=True,
        capture_output=True,
    )
    assert completed.stdout.strip() == '42'
